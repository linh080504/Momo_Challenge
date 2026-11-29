import re
from datetime import datetime
from email import policy
from email.parser import HeaderParser

import idna

from ..analyzer.contract import AnalyzerError
from ..analyzer.providers.ocr import image_for
from .public_page import public_text
from .url_gateway import TENANT_SUFFIX, inspect_url

AUTH_RESULT = re.compile(r"(?:^|;)\s*(spf|dkim|dmarc)\s*=\s*([a-z]+)", re.IGNORECASE)
EDITORS = {"photoshop": "Adobe Photoshop", "lightroom": "Adobe Lightroom", "gimp": "GIMP", "snapseed": "Snapseed"}


def item(label, value, status="observed", detail=None):
    return {"label": label, "value": value, "status": status, **({"detail": detail} if detail else {})}


def domain_of(address):
    try:
        parsed = inspect_url(address)
        return parsed if parsed["lookup_allowed"] else None
    except (ValueError, UnicodeError):
        return None


def email_metadata(headers):
    message = HeaderParser(policy=policy.default).parsestr(headers)
    rows = []
    addresses = {}
    for header in ("From", "Sender", "Reply-To"):
        try:
            values = {idna.encode(address.domain, uts46=True).decode("ascii")
                      for field in message.get_all(header, []) for address in field.addresses if address.domain}
        except (TypeError, ValueError, UnicodeError):
            values = set()
        if values:
            addresses[header] = values
            rows.append(item(header, ", ".join(sorted(values)[:6])))
    from_hosts = addresses.get("From", set())
    from_roots = {TENANT_SUFFIX(host).top_domain_under_public_suffix or host for host in from_hosts}
    reply_roots = {TENANT_SUFFIX(host).top_domain_under_public_suffix or host for host in addresses.get("Reply-To", set())}
    if from_roots and reply_roots and from_roots.isdisjoint(reply_roots):
        rows.append(item("Đối chiếu Reply-To", "Khác miền với From", "signal",
                         "Đối chiếu kênh chính thức trước khi trả lời. Dịch vụ gửi hộ cũng có thể dùng miền khác."))
    fields = message.get_all("Authentication-Results", [])
    for method in ("spf", "dkim", "dmarc"):
        outcomes = {outcome.lower() for field in fields for key, outcome in AUTH_RESULT.findall(str(field))
                    if key.lower() == method and outcome.lower() in
                    {"pass", "fail", "softfail", "none", "neutral", "permerror", "temperror", "policy"}}
        rows.append(item(method.upper(), ", ".join(sorted(outcomes)) if outcomes else "Chưa có dữ liệu", "unverified",
                         "Kết quả ghi trong header do bạn cung cấp. PayPause chưa xác minh độc lập."))
    return rows


def image_metadata(data):
    image = image_for(data)
    if image is None:
        raise AnalyzerError(422, "Hãy chọn ảnh PNG hoặc JPEG.")
    rows = [item("Định dạng", "PNG" if data.image_mime == "image/png" else "JPEG"),
            item("Kích thước", f"{image.width} × {image.height} px")]
    try:
        exif = image.getexif()
        if not exif:
            return rows + [item("EXIF", "Chưa thấy dữ liệu", "unverified")]
        rows.append(item("EXIF", "Có thông tin đi kèm"))
        dates = exif.get_ifd(34665)
        if isinstance(value := dates.get(36867) or exif.get(306), str):
            try:
                stamp = datetime.strptime(value, "%Y:%m:%d %H:%M:%S")
                rows.append(item("Thời gian ghi trong EXIF", stamp.isoformat(sep=" "), "unverified"))
            except ValueError:
                rows.append(item("Thời gian ghi trong EXIF", "Định dạng thời gian không hợp lệ", "signal"))
        software = str(exif.get(305, "")).casefold()
        editor = next((name for key, name in EDITORS.items() if key in software), None)
        if editor:
            rows.append(item("Phần mềm ghi trong EXIF", editor, "signal", "Ảnh có thể đã được xuất hoặc xử lý bằng trình chỉnh sửa."))
    except (OSError, TypeError, ValueError, AttributeError, SyntaxError):
        rows.append(item("EXIF", "Chưa đọc được dữ liệu", "unverified"))
    return rows


def analyze_metadata(data):
    if data.kind == "email":
        if not data.headers.strip():
            raise AnalyzerError(422, "Hãy dán phần header email.")
        try:
            return email_metadata(data.headers)
        except (ValueError, TypeError, AttributeError, IndexError, UnicodeError, RecursionError) as exc:
            raise AnalyzerError(422, "Không đọc được cấu trúc header email.") from exc
    if data.kind == "image":
        return image_metadata(data)
    if data.kind == "chat":
        return [item(label, str(count), detail="Số liệu do bạn cung cấp.") for label, count in (
            ("Số tin trong 5 phút", data.messages_5min), ("Thời gian phản hồi ngắn nhất (giây)", data.shortest_reply_seconds),
        ) if count is not None]
    rows = []
    if data.sender.strip():
        masked = public_text(data.sender.strip(), 80)
        rows.append(item("Người gửi khai báo", masked, "unverified"))
    if data.sent_at:
        try:
            sent_at = datetime.fromisoformat(data.sent_at)
        except ValueError as exc:
            raise AnalyzerError(422, "Thời gian gửi chưa đúng định dạng.") from exc
        rows.append(item("Thời gian gửi khai báo", sent_at.isoformat(sep=" ")))
    expected = domain_of(data.claimed_domain) if data.claimed_domain else None
    if data.claimed_domain and expected is None:
        raise AnalyzerError(422, "Hãy nhập tên miền chính thức để đối chiếu.")
    if expected and "." in data.sender:
        sender_domain = domain_of(data.sender.rsplit("@", 1)[-1])
        if sender_domain is not None and sender_domain["registered_domain"] != expected["registered_domain"]:
            rows.append(item("Đối chiếu miền người gửi", "Khác miền đăng ký", "signal",
                             "Dựa trên thông tin do bạn cung cấp."))
    if data.url:
        target = domain_of(data.url)
        if target is None:
            raise AnalyzerError(422, "Hãy nhập URL công khai hợp lệ.")
        rows.append(item("Tên miền trong URL", target["host"]))
        if expected:
            same = expected["registered_domain"] == target["registered_domain"]
            rows.append(item("Đối chiếu tổ chức khai báo", "Cùng miền đăng ký" if same else "Khác miền đăng ký",
                             "observed" if same else "signal", "Tên miền chính thức do bạn nhập."))
    return rows
