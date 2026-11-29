import re
import unicodedata

from .rules import ORDER_TASK_CONTEXT

VERSION = "2026-11-27.1"
BANK = "https://www.vietcombank.com.vn/vi-VN/KHCN/Danh-sach-nguyen-tac-GDAT/"
CARDS = {
    "G1": ("Xác minh yêu cầu qua số công khai của cơ quan hoặc đơn vị được nhắc đến.", BANK),
    "G2": ("Liên lạc với người quen qua số cũ hoặc một kênh liên lạc đã biết.",
           "https://consumer.ftc.gov/consumer-alerts/2025/03/what-are-signs-scam"),
    "G3": ("Kiểm tra trang tuyển dụng chính thức. Dừng lại nếu được yêu cầu phí, tiền cọc hoặc mã xác thực.",
           "https://vietcombank.com.vn/vi-VN/Trang-thong-tin-dien-tu/Articles/2025/08/20/20250819_NMH_Canh-bao-lua-dao-VCBxVietlott"),
    "order-task": ("Cảnh báo về lời mời làm cộng tác viên trực tuyến và yêu cầu ứng tiền xử lý đơn hàng.",
                   "https://cdcsnd1.bocongan.gov.vn/print/10722/nhan-dien-cac-thu-doan-lua-dao-truc-tuyen"),
    "G4": ("Kiểm tra người nhận và lịch sử giao dịch trực tiếp trong ứng dụng ngân hàng.", BANK),
    "mistaken-transfer": ("Nếu có giao dịch chuyển nhầm, hãy nhờ ngân hàng hoặc ví tra soát và hướng dẫn hoàn trả qua kênh chính thức.",
                          "https://bocongan.gov.vn/bai-viet/canh-giac-thu-doan-lua-dao-va-quy-trinh-xu-ly-an-toan-khi-chuyen-nham-tien-qua-tai-khoan-1770361075"),
    "G5": ("Tự mở ứng dụng chính thức. Giữ riêng mã xác thực và mật khẩu.",
           "https://www.momo.vn/hoi-dap/nhan-biet-dau-hieu-lua-dao-nhu-the-nao"),
    "black-friday": ("Mở cửa hàng từ ứng dụng hoặc địa chỉ bạn đã biết và kiểm tra người bán trước khi thanh toán ưu đãi.",
                     "https://consumer.ftc.gov/consumer-alerts/2025/11/how-avoid-online-shopping-scam-holiday-season"),
}
SEASONAL = re.compile(r"\bblack[ -]+friday\b", re.I)


def retrieve_guidance(matches, url_suspicious, text="", verified_hosts=()):
    groups = dict.fromkeys(rule.scenario.split(".")[0] for rule, _ in matches if rule.scenario)
    if url_suspicious:
        groups.setdefault("G5", None)
    keys = ["black-friday"] if SEASONAL.search(text) else []
    if any(rule.scenario == "G4.1" and rule.context for rule, _ in matches):
        groups.pop("G4", None)
        keys.append("mistaken-transfer")
    if any(rule.context == ORDER_TASK_CONTEXT for rule, _ in matches):
        groups.pop("G3", None)
        keys.append("order-task")
    keys.extend(groups)
    guidance = [{"id": f"paypause-taxonomy-{key}", "text": CARDS[key][0], "source_url": CARDS[key][1],
                 "version": VERSION} for key in keys[:3]]
    if "km.vtmoney.vn" in verified_hosts:
        plain = "".join(char for char in unicodedata.normalize("NFD", text.casefold())
                        if not unicodedata.combining(char)).replace("đ", "d")
        if re.search(r"\bdao\s+vang\b", plain):
            guidance.insert(0, {
                "id": "viettel-money-dao-vang",
                "text": "Viettel Money từng công bố chương trình Đảo Vàng. Thể lệ năm 2023 ghi chương trình đã kết thúc.",
                "source_url": "https://viettelmoney.vn/daovang2023/",
                "version": VERSION,
            })
    return guidance[:3]
