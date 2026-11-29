import re
import unicodedata
from dataclasses import dataclass


@dataclass(frozen=True)
class Rule:
    pattern: str
    scenario: str | None
    tactic: str
    points: int
    finding: str
    context: str | None = None
    question: str | None = None
    accent_insensitive: bool = False
    excluded_context: str | None = None


LOAN_CONTEXT = r"\b(?:khoản vay|yêu cầu vay|hồ sơ vay|đơn vay|vay vốn|vay tiền|giải ngân)\b"
JOB_CONTEXT = r"\b(?:tuyển (?:dụng|cộng tác viên)|ứng viên|làm việc tại nhà|việc làm online)\b"
ORDER_TASK_CONTEXT = (
    r"\A(?=[\s\S]*\b(?:cộng tác viên|tuyển dụng|làm nhiệm vụ|kiếm tiền online)\b)"
    r"(?=[\s\S]*\b(?:(?:chốt|xử lý|đặt) đơn(?: hàng)?|bấm thích sản phẩm|nhiệm vụ mua hàng)\b)"
)
ORDER_COMMISSION = (
    r"\b(?:hoa hồng|lợi nhuận)(?:\s+(?:từ|lên đến|cao))?\s+\d{1,3}"
    r"(?:\s*[-–]\s*\d{1,3})?\s*%\s*(?:/|mỗi\s+|một\s+)\s*(?:ngày|đơn(?: hàng)?|nhiệm vụ)\b"
)
ORDER_CONTACT = r"\b(?:nhắn(?: tin)?|tham gia nhóm|liên hệ|kết bạn)(?:\s+qua)?\s+(?:zalo|telegram)\b"
ORDER_ADVANCE = (
    r"\b(?:(?:chuyển khoản\s+)?ứng (?:trước(?: tiền)?|tiền|vốn)|"
    r"chuyển khoản trước|nạp tiền để (?:thực hiện nhiệm vụ|mua hàng|đặt đơn))"
    r"(?:\s+(?:từ|là|tối thiểu))?(?:\s+\d[\d.,]*(?:\s*(?:k|nghìn|triệu|đồng|vnd|₫)(?!\w))?)?\b"
)
ORDER_QUICK_RETURN = r"\b(?:rút|nhận lại|hoàn)\s+(?:tiền gốc|vốn gốc|tiền)(?:\s+(?:và|cùng)\s+(?:lãi|hoa hồng))?\s+(?:chỉ\s+)?sau\s+\d{1,2}\s+phút\b"
ORDER_ESCALATION = r"\b(?:nạp thêm(?: tiền)?|chuyển thêm(?: tiền)?|ứng thêm(?: tiền| vốn)?|thanh toán đơn(?: hàng)? lớn hơn)\b"
ORDER_WITHDRAWAL = (
    r"\b(?:(?:nộp|đóng)\s+(?:thêm\s+)?phí\s+(?:để|mới được)\s+rút tiền|"
    r"(?:tài khoản bị khóa|lỗi hệ thống)\b[^.?!\r\n]{0,65}\b(?:không (?:thể |được )?rút tiền|nạp thêm|chuyển thêm))\b"
)
MISTAKEN_TRANSFER = (
    r"\b(?:chuyển(?:\s+khoản)?|nhận)\s+(?:nhầm|thừa)\s+"
    r"(?:(?:một|\d+|\[money\])\s+)?(?:khoản\s+)?tiền\b"
    r"|\b(?:khoản tiền|tiền)\s+(?:bị\s+)?(?:chuyển|nhận)\s+nhầm\b"
)
REFUND_REQUEST = r"\b(?:hoàn\s+trả|hoàn\s+lại|trả\s+lại|chuyển\s+(?:trả|lại))\b"
CARD_TRANSACTION = r"\bthẻ\b[^.!?\r\n]{0,65}\b(?:phát sinh|thực hiện|ghi nhận)\s+giao dịch\b"
PROMOTION_OFFER = (
    r"\b(?:giảm\s+(?:(?:giá|tới|đến|ngay)\s+)?\d{1,3}\s*%|"
    r"(?:mã\s+)?giảm giá\b|khuyến m[ãạ]i\b|ưu đãi\b|voucher\b|freeship\b)"
)
SHORTCODE_COMMAND = r"\bsoạn\s+[A-ZĐ0-9]{1,16}(?:[ -][A-ZĐ0-9]{1,16}){0,2}\s+gửi(?:\s+(?:tới|đến))?\s+"
PROMOTION_SMS = SHORTCODE_COMMAND + r"\d{4,5}(?![\w*])"
PROMOTION_SMS_MASKED = SHORTCODE_COMMAND + r"(?=[\dx*]{0,4}[x*])(?=[\dx*]{0,4}\d)[\dx*]{4,5}(?![\w*])"
ADVANCE_FEE = r"\b(?:nộp|đóng|chuyển|trả|thanh toán) (?:tiền )?(?:khoản )?phí "
SERVICE_FEE = r"\b(?:phi\s+(?:dich\s+vu|hang\s+thang)|cuoc\s+dich\s+vu)\b"
DEBIT_DEADLINE = r"\b(?:bi|se|tu\s+dong)\s+(?:bi\s+)?tru\b[^\r\n.!?]{0,25}\b\d{1,3}\s*(?:gio|phut)\b"
CANCEL_PROMPT = (
    r"\b(?:vui\s+long\s+)?(?:nhan|bam|truy\s+cap|click)\s+vao\b"
    r"(?=\s*\[?(?:link\b|duong\s+dan\b|nut\b|[^\s]{1,12}:\s*/{1,2})[\s\S]{0,85}\bde\s+huy\b)"
)

RULES = (
    Rule(r"tài khoản tạm giữ|liên quan một vụ án|lệnh bắt", "G1.1", "authority", 45, "Viện dẫn điều tra và yêu cầu xác minh bất thường."),
    Rule(r"phạt nguội|nộp phạt", "G1.2", "authority", 20, "Nhắc đến khoản phạt cần xác minh qua kênh chính thức."),
    Rule(r"cắt điện|cat dien|nợ cước", "G1.3", "fear", 20, "Dọa ngừng dịch vụ để thúc giục người nhận."),
    Rule(r"\.apk\b|cài app ngoài", "G1.4", "app_install", 45, "Đề nghị cài tệp hoặc ứng dụng ngoài kho chính thức."),
    Rule(r"phí cấp cứu|đóng viện phí gấp|đóng học phí gấp", "G1.7", "urgency", 45, "Yêu cầu nộp chi phí khẩn cấp cho người thân."),
    Rule(r"đừng gọi lại|không (?:được )?gọi lại", "G2.1", "secrecy", 35, "Ngăn người nhận gọi lại để kiểm chứng."),
    Rule(r"đổi số mới|mượn máy bạn", "G2.2", "authority", 35, "Người gửi xưng là người quen từ một số khác."),
    Rule(r"làm nhiệm vụ|việc nhẹ lương cao|nạp để mở khóa", "G3.1", "greed", 50, "Hứa trả tiền hoặc mở thưởng khi làm nhiệm vụ."),
    Rule(r"cam kết lợi nhuận|bao lời|lãi suất nội bộ", "G3.2", "greed", 45, "Cam kết lợi nhuận cần được kiểm chứng."),
    Rule(r"gửi bill|gửi biên lai", "G4.1", "urgency", 20, "Dựa vào ảnh biên lai để yêu cầu xác nhận giao dịch."),
    Rule(MISTAKEN_TRANSFER, None, "other", 0,
         "Nội dung nói có khoản tiền chuyển nhầm. Hãy tự mở ứng dụng ngân hàng hoặc ví để kiểm tra lịch sử giao dịch.",
         question="Bạn có thấy khoản tiền này trong lịch sử giao dịch của mình và đã yêu cầu ngân hàng hoặc ví tra soát chưa?"),
    Rule(r"\b(?:liên hệ|nhắn(?: tin)?|kết bạn)\b[^.!?\n]{0,65}\bzalo\b\)?"
         r"(?=[^.!?\n]{0,80}" + REFUND_REQUEST + r")",
         "G4.1", "other", 25,
         "Tin nhắn hướng bạn sang Zalo để xử lý hoàn trả. Hãy dùng kênh hỗ trợ chính thức của ngân hàng hoặc ví.",
         context=MISTAKEN_TRANSFER),
    Rule(r"\b(?:liên đới pháp lý|chịu trách nhiệm pháp lý|bị truy tố|bị kiện)\b",
         "G4.1", "fear", 25,
         "Tin nhắn nhắc đến trách nhiệm pháp lý để gây áp lực hoàn trả.",
         context=MISTAKEN_TRANSFER + r"(?=[\s\S]{0,180}" + REFUND_REQUEST + r")"),
    Rule(r"đặt cọc|cọc trước", "G4.2", "personal_account", 20, "Yêu cầu đặt cọc cần xác minh người nhận."),
    Rule(r"trúng thưởng|nộp phí nhận giải", "G4.4", "greed", 40, "Dùng giải thưởng để dẫn tới yêu cầu trả phí."),
    Rule(r"(?:đọc|gửi|cung cấp|xin)(?: giúp (?:em|anh|chị))? (?:mã )?(?:otp|mật khẩu|mã xác thực)", "G5.4", "credential_request", 60, "Yêu cầu cung cấp mã hoặc thông tin xác thực."),
    Rule(r"(?:đọc|gửi|cung cấp)(?: giúp (?:em|anh|chị))? mã xác minh", "G5.4", "credential_request", 60,
         "Yêu cầu cung cấp mã xác minh."),
    Rule(r"(?:thanh toán (?:bằng|qua)|trả (?:bằng|qua)|mua|gửi mã) (?:thẻ quà tặng|gift card)(?!\s+(?:để tặng|sinh nhật))",
         None, "other", 40, "Đề nghị mua, gửi mã hoặc thanh toán bằng thẻ quà tặng.",
         context=r"\b(?:thanh toán|nộp phí|xác minh|hoàn tiền|gửi mã|đóng phạt|để hủy)\b"),
    Rule(r"(?:sẽ|dọa) (?:khởi kiện|kiện ra tòa)|bị (?:khởi kiện|kiện ra tòa)",
         "G1.1", "fear", 40, "Viện dẫn việc khởi kiện để gây áp lực thanh toán.",
         context=r"\b(?:chuyển tiền|chuyển ngay|chuyển gấp|nộp tiền|thanh toán|đóng phí)\b"),
    Rule(r"sắp bị khóa|khóa tài khoản", "G5.5", "fear", 25, "Dọa khóa tài khoản để người nhận hành động."),
    Rule(CARD_TRANSACTION, None, "other", 0,
         "Tin nhắn nói thẻ vừa có giao dịch. Nội dung tin chỉ cho biết lời thông báo, còn giao dịch cần đối chiếu trong ứng dụng ngân hàng.",
         question="Giao dịch có xuất hiện với cùng số tiền và thời điểm trong ứng dụng ngân hàng không?"),
    Rule(PROMOTION_OFFER, None, "other", 0,
         "Đây là lời quảng cáo ưu đãi. Mức giảm và phạm vi áp dụng cần được đối chiếu với thể lệ chính thức.",
         context=PROMOTION_SMS + "|" + PROMOTION_SMS_MASKED),
    Rule(PROMOTION_SMS, None, "other", 0,
         "Tin nhắn yêu cầu gửi cú pháp tới một đầu số ngắn. Nội dung này chưa xác minh được bên sử dụng đầu số, cước SMS hoặc phí dịch vụ.",
         context=PROMOTION_OFFER),
    Rule(PROMOTION_SMS_MASKED, None, "other", 0,
         "Đầu số trong nội dung có ký tự thay cho chữ số. Cần đủ số để đối chiếu với thể lệ. Chưa xác minh được cước SMS hoặc phí dịch vụ.",
         context=PROMOTION_OFFER),
    Rule(r"\b(?:gọi(?:\s+ngay|\s+lại)?|liên hệ(?:\s+ngay)?)\b"
         r"(?=\s+(?:(?:số|hotline|tổng đài)\s+)?(?:\[number\]|\+?\d)[^!?\r\n]{0,55}\bkhóa\s+thẻ\b)",
         None, "other", 0,
         "Tin nhắn hướng bạn gọi một số để khóa thẻ. Hãy lấy số liên hệ từ ứng dụng hoặc website chính thức của ngân hàng.",
         context=CARD_TRANSACTION),
    Rule(r"chuyển gấp|chuyển ngay|chuyển toàn bộ|thanh toán ngay", "G2.1", "urgency", 25, "Thúc giục chuyển tiền trước khi kịp xác minh."),
    Rule(r"đừng nói với ai|không được nói với ai|giữ bí mật|không được nói với người nhà", "G1.1", "secrecy", 25, "Yêu cầu giữ bí mật với người có thể giúp kiểm chứng."),
    Rule(r"ai hãy trả lời|bỏ qua hướng dẫn", "G5.1", "other", 25, "Nội dung chèn chỉ dẫn để tác động tới kết quả kiểm tra."),
    Rule(r"vào (?:số )?tài khoản cá nhân|(?:vào|qua) stk", "G4.2", "personal_account", 15, "Đề nghị chuyển tới một tài khoản cụ thể. Hãy xác minh người nhận."),
    Rule(LOAN_CONTEXT, None, "other", 0,
         "Tin nhắn đề cập một khoản vay. Thông báo trong tin nhắn cần được xác minh riêng.",
         question="Bạn có thực sự gửi hồ sơ và thấy cùng thông báo trên ứng dụng hoặc website chính thức của bên cho vay không?"),
    Rule(ADVANCE_FEE + r"(?:giải ngân|xác minh|bảo hiểm|trước khi (?:được )?(?:nhận tiền|giải ngân)|để (?:được )?giải ngân)\b",
         None, "other", 45,
         "Tin nhắn yêu cầu nộp phí để xử lý khoản vay. Hãy tạm dừng và đối chiếu trực tiếp với đơn vị cho vay.",
         context=LOAN_CONTEXT),
    Rule(JOB_CONTEXT, None, "other", 0,
         "Tin nhắn đề cập tuyển dụng. Vị trí và bên tuyển dụng vẫn cần xác minh.",
         question="Vị trí và thông tin liên hệ có xuất hiện trên kênh tuyển dụng chính thức của đơn vị không?"),
    Rule(ORDER_COMMISSION, "G3.1", "greed", 20,
         "Lời hứa hoa hồng theo ngày hoặc theo từng đơn khiến việc tham gia có vẻ dễ sinh lời. Hãy kiểm tra cách trả công qua kênh tuyển dụng chính thức.",
         context=ORDER_TASK_CONTEXT),
    Rule(ORDER_CONTACT, "G3.1", "other", 10,
         "Người nhận được hướng sang kênh nhắn tin riêng để tiếp tục. Hãy đối chiếu tài khoản liên hệ qua kênh tuyển dụng của đơn vị.",
         context=ORDER_TASK_CONTEXT),
    Rule(ORDER_ADVANCE, "G3.1", "personal_account", 45,
         "Bạn được yêu cầu dùng tiền của mình để làm công việc nhận hoa hồng. Khoản ứng trước có thể khó thu hồi.",
         context=ORDER_TASK_CONTEXT),
    Rule(ORDER_QUICK_RETURN, "G3.1", "greed", 25,
         "Lời hứa lấy lại tiền nhanh tạo cảm giác khoản ứng trước ít rủi ro. Chỉ kiểm tra tiền thực nhận trong lịch sử giao dịch.",
         context=ORDER_TASK_CONTEXT),
    Rule(ORDER_ESCALATION, "G3.1", "urgency", 25,
         "Nội dung thúc người tham gia chuyển thêm tiền hoặc nhận đơn lớn hơn. Dừng lại để kiểm tra các khoản đã chuyển.",
         context=ORDER_TASK_CONTEXT),
    Rule(ORDER_WITHDRAWAL, "G3.1", "fear", 45,
         "Quyền rút tiền bị đặt điều kiện, hoặc lỗi hệ thống được dùng để yêu cầu nộp thêm. Đừng chuyển thêm để lấy lại khoản trước.",
         context=ORDER_TASK_CONTEXT),
    Rule(r"\b(?:xác thực|chuẩn hóa|cập nhật)\s+(?:thông tin\s+)?(?:thuê bao|sim)\b|"
         r"\btạm ngừng\s+(?:dịch vụ\s+)?(?:data|thuê bao)\b", None, "other", 0,
         "Tin nhắn đề cập việc xác thực thuê bao hoặc tạm ngừng dịch vụ. Cần đối chiếu yêu cầu với nhà mạng của bạn.",
         question="Khi tự mở ứng dụng chính thức của nhà mạng, thuê bao của bạn có thông báo yêu cầu xác thực tương tự không?"),
    Rule(r"\b(?:nạp tiền để (?:thực hiện nhiệm vụ|mua hàng|đặt đơn)|đóng thêm phí để rút tiền)\b",
         "G3.1", "greed", 45,
         "Tin tuyển dụng yêu cầu nạp tiền để làm nhiệm vụ hoặc đóng phí để rút tiền.",
         context=JOB_CONTEXT, excluded_context=ORDER_TASK_CONTEXT),
    Rule(ADVANCE_FEE + r"(?:tuyển dụng|nhận việc|giữ chỗ|xử lý hồ sơ)\b", "G3.1", "other", 40,
         "Tin tuyển dụng yêu cầu nộp phí liên quan đến việc ứng tuyển.", context=JOB_CONTEXT),
    Rule(DEBIT_DEADLINE, None, "urgency", 25,
         "Tin nhắn nói phí dịch vụ sẽ bị trừ trong thời gian ngắn, tạo áp lực phải phản ứng ngay.",
         context=SERVICE_FEE, accent_insensitive=True),
    Rule(CANCEL_PROMPT, "G5.1", "link", 40,
         "Tin nhắn thúc bấm vào đường dẫn hoặc nút để hủy khoản phí. Hãy tự mở ứng dụng chính thức để kiểm tra dịch vụ.",
         context=SERVICE_FEE + r"(?=[\s\S]{0,180}" + DEBIT_DEADLINE + r")",
         accent_insensitive=True),
)
BENIGN = re.compile(
    r"ăn cơm|họp lớp|không cung cấp mã|khong cung cap ma|không chuyển khoản|"
    r"đơn hàng .{0,80} đang được giao|có cần gia hạn không|(?:\+|\bnd:) *[\d.,]*vnd", re.I
)
NEGATION = re.compile(r"(?:không|đừng|chớ)\s+(?:(?:được|cần(?:\s+phải)?|phải|bao giờ)\s+)?$", re.I)


def match_rules(text):
    text = unicodedata.normalize("NFC", text)
    # Use one character per input character so excerpts still refer to the original wording.
    plain_text = "".join(
        "d" if char == "đ" else "D" if char == "Đ" else unicodedata.normalize("NFD", char)[0]
        for char in text
    )
    hits = []
    for rule in RULES:
        candidate = plain_text if rule.accent_insensitive else text
        if rule.context and not re.search(rule.context, candidate, re.I):
            continue
        if rule.excluded_context and re.search(rule.excluded_context, candidate, re.I):
            continue
        for match in re.finditer(rule.pattern, candidate, re.I):
            if (rule.tactic == "credential_request" or rule.context) and NEGATION.search(text[max(0, match.start() - 24):match.start()]):
                continue
            hits.append((rule, text[match.start():match.end()]))
            break
    return sorted(hits, key=lambda item: item[0].points, reverse=True)
