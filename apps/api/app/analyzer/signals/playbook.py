import re

from ...kit import domain_check
from .rules import (
    CARD_TRANSACTION, DEBIT_DEADLINE, JOB_CONTEXT, LOAN_CONTEXT, MISTAKEN_TRANSFER,
    ORDER_ADVANCE, ORDER_COMMISSION, ORDER_CONTACT, ORDER_ESCALATION, ORDER_QUICK_RETURN, ORDER_WITHDRAWAL,
    PROMOTION_SMS, PROMOTION_SMS_MASKED,
)

STAGES = (
    "Tạo lý do để tiếp cận",
    "Dẫn sang kênh khác hoặc gây áp lực",
    "Yêu cầu tiền hoặc thông tin nhạy cảm",
)
ORDER_TASK_STAGES = (
    "Mời làm cộng tác viên và hứa trả hoa hồng",
    "Chuyển sang nhóm chat hoặc đầu mối riêng",
    "Yêu cầu ứng tiền để xử lý đơn",
    "Thúc ứng thêm tiền hoặc nhận đơn lớn hơn",
    "Đặt điều kiện để rút tiền",
)
ORDER_TASK_SIGNALS = {
    ORDER_COMMISSION: 1, ORDER_CONTACT: 2, ORDER_ADVANCE: 3, ORDER_QUICK_RETURN: 1,
    ORDER_ESCALATION: 4, ORDER_WITHDRAWAL: 5,
}
ORDER_TASK_FOLLOWUPS = (
    "Có thể được mời sang nhóm chat riêng để nhận việc.",
    "Có thể được yêu cầu ứng tiền để làm một đơn thử.",
    "Việc hoàn một phần tiền hoặc số dư hiển thị trên màn hình có thể được dùng để tạo lòng tin.",
    "Những lần sau có thể xuất hiện yêu cầu chuyển tiền nhiều hơn để tiếp tục hoặc để rút số dư.",
    "Có thể tiếp tục bị yêu cầu đóng tiền với lý do sửa lỗi hoặc mở khóa khoản rút.",
)
ORDER_TASK_ACTIONS = (
    ("Dừng chuyển tiền", "Giữ lại tiền của mình và dừng các yêu cầu ứng vốn, đóng phí hoặc nạp thêm."),
    ("Lưu bằng chứng và ngừng liên lạc", "Chụp lại cuộc trao đổi, lưu biên lai nếu có và dùng chức năng chặn, báo cáo của nền tảng."),
    ("Báo ngay nếu đã chuyển tiền", "Liên hệ ngân hàng hoặc ví qua ứng dụng chính thức để tra soát. Giữ chứng từ để trình báo công an khi cần."),
)
ORDER_TASK_QUESTIONS = [
    "Mình có tìm được tin tuyển này trên kênh tuyển dụng chính thức của đơn vị không?",
    "Vì sao một công việc trả công lại yêu cầu mình ứng tiền hoặc chuyển tiền cho một người chưa xác minh?",
    "Tiền đã thật sự về ngân hàng hoặc ví của mình, hay mình chỉ thấy con số hiện trên màn hình của họ?",
]
CASES = {
    "mistaken_transfer": (
        "Yêu cầu hoàn trả tiền chuyển nhầm",
        "Tin nhắn nói bạn nhận nhầm tiền để mở đầu yêu cầu hoàn trả. Việc thúc ép hoặc chuyển sang kênh liên hệ riêng làm tăng rủi ro.",
        "Họ có thể thúc bạn hoàn tiền trước khi ngân hàng tra soát.",
        ["Tự mở ứng dụng ngân hàng hoặc ví để kiểm tra lịch sử giao dịch.",
         "Nếu có khoản tiền lạ, nhờ ngân hàng hoặc ví tra soát trước khi hoàn trả."],
        ["Mình có thấy tiền thật trong lịch sử giao dịch không?", "Yêu cầu hoàn trả có đến từ kênh hỗ trợ chính thức không?"],
    ),
    "card_alert": (
        "Thông báo giao dịch thẻ",
        "Thông báo về giao dịch lạ có thể là cảnh báo thật. Nếu có số gọi lại trong tin, hãy xác minh số đó qua kênh chính thức.",
        "Nếu đây là mạo danh, người liên hệ có thể hỏi thông tin thẻ hoặc mã xác thực.",
        ["Mở ứng dụng ngân hàng để đối chiếu giao dịch.", "Nếu thấy giao dịch lạ, khóa thẻ trong ứng dụng và liên hệ ngân hàng qua kênh chính thức."],
        ["Số tiền và thời gian có khớp lịch sử không?", "Mình đã lấy số hỗ trợ trực tiếp từ ứng dụng ngân hàng chưa?"],
    ),
    "authority": (
        "Mạo danh cơ quan hoặc tổ chức",
        "Nội dung viện dẫn thẩm quyền, sự cố khẩn cấp hoặc nghĩa vụ pháp lý để thúc bạn làm theo trước khi kịp xác minh.",
        "Họ có thể tiếp tục gây áp lực hoặc yêu cầu bạn thực hiện một giao dịch.",
        ["Tạm dừng trao đổi về tiền hoặc dữ liệu cá nhân.", "Tự tìm kênh công khai của cơ quan được nhắc đến để xác minh."],
        ["Mình có thể kiểm tra yêu cầu này qua đầu mối độc lập không?", "Có ai đang giục mình giữ bí mật hoặc quyết định ngay không?"],
    ),
    "credential": (
        "Yêu cầu mã xác thực hoặc thông tin đăng nhập",
        "Nội dung yêu cầu thông tin dùng để xác nhận quyền truy cập hoặc giao dịch.",
        "Họ có thể hỏi thêm thông tin để tiếp tục quá trình xác minh giả.",
        ["Giữ riêng OTP và mật khẩu.", "Tự mở ứng dụng chính thức để kiểm tra yêu cầu."],
        ["Mình có tự bắt đầu thao tác xác thực này không?", "Ứng dụng chính thức đang hiển thị yêu cầu gì?"],
    ),
    "job_offer": (
        "Mời việc làm, nhận thưởng hoặc đầu tư",
        "Nội dung dùng lời hứa thu nhập, giải thưởng hoặc lợi nhuận để thu hút người nhận.",
        "Họ có thể yêu cầu nộp thêm tiền trước khi nhận thưởng hoặc rút tiền.",
        ["Tạm dừng mọi khoản phí hoặc tiền cọc.", "Kiểm tra đơn vị và điều khoản qua trang chính thức."],
        ["Có ai yêu cầu mình trả tiền trước để được nhận tiền không?"],
    ),
    "loan": (
        "Thông báo khoản vay và phí giải ngân",
        "Nội dung đề cập hồ sơ vay hoặc khoản giải ngân. Yêu cầu đóng phí để nhận khoản vay là dấu hiệu cần kiểm chứng trực tiếp với bên cho vay.",
        "Nếu có dấu hiệu thu phí trước, người gửi có thể yêu cầu nộp thêm một khoản phí khác.",
        ["Kiểm tra hồ sơ vay trong ứng dụng hoặc website chính thức.", "Tạm dừng trả phí theo hướng dẫn trong tin nhắn."],
        ["Mình có chủ động gửi hồ sơ vay không?", "Đơn vị cho vay công bố khoản phí này ở đâu?"],
    ),
    "service_fee": (
        "Thông báo trừ phí dịch vụ và hướng dẫn hủy",
        "Thông báo dùng thời hạn trừ phí để thúc người nhận thao tác. Đường dẫn hủy cần được đối chiếu với kênh quản lý dịch vụ chính thức.",
        "Trang hủy có thể yêu cầu đăng nhập hoặc nhập mã xác thực.",
        ["Tự mở ứng dụng quản lý dịch vụ và kiểm tra gói đang dùng.", "Giữ riêng mật khẩu và mã xác thực."],
        ["Mình có thấy khoản phí hoặc gói này trong ứng dụng chính thức không?"],
    ),
    "acquaintance": (
        "Giả danh người quen",
        "Lời nhắn có dấu hiệu tạo áp lực hoặc ngăn bạn kiểm tra người đang liên hệ.",
        "Người gửi có thể hối thúc chuyển tiền trước khi bạn gọi lại.",
        ["Gọi người quen qua số đã lưu trước đó.", "Chỉ quyết định sau khi xác nhận được người đang nhắn."],
        ["Mình đã gọi lại qua số cũ chưa?", "Ai có thể xác nhận tình huống này?"],
    ),
    "payment": (
        "Yêu cầu thanh toán hoặc hoàn tiền",
        "Nội dung đề cập giao dịch cần đối chiếu với lịch sử và thông tin người nhận.",
        "Nếu chưa xác minh được, người gửi có thể tiếp tục thúc thanh toán.",
        ["Kiểm tra giao dịch và người nhận trong ứng dụng ngân hàng hoặc ví.", "Dừng lại nếu tên người nhận hoặc số tiền không khớp."],
        ["Người nhận có đúng với người mình đã xác minh không?"],
    ),
    "link": (
        "Dẫn tới link hoặc ứng dụng cần kiểm tra",
        "Link hoặc yêu cầu cài ứng dụng cần được đối chiếu với địa chỉ chính thức và dữ liệu cảnh báo.",
        "Trang đích có thể đưa ra yêu cầu đăng nhập, cung cấp dữ liệu hoặc thanh toán.",
        ["Tự mở website hoặc ứng dụng chính thức.", "Giữ riêng thông tin đăng nhập và mã xác thực."],
        ["Tên miền có khớp với website chính thức mình tìm độc lập không?"],
    ),
}
SCENARIOS = {"G1": "authority", "G2": "acquaintance", "G3": "job_offer", "G4": "payment", "G5": "link"}
ALIASES = {"bộ công an": "bocongan.gov.vn", "cơ quan công an": "bocongan.gov.vn",
           "công an": "bocongan.gov.vn", "cơ quan thuế": "gdt.gov.vn", "tổng cục thuế": "gdt.gov.vn",
           "vcb": "vietcombank.com.vn"}
ORGANIZATIONS = {
    **domain_check.OFFICIAL, "gdt.gov.vn": "Cơ quan thuế", "bocongan.gov.vn": "Cơ quan Công an",
    "fptshop.com.vn": "FPT Shop",
}


def find_organizations(text, domains):
    found = {host for domain in domains if (host := domain.removeprefix("www.")) in ORGANIZATIONS}
    published_brands = {domain_check.PUBLISHED_HOSTS[host][0] for host in domains if host in domain_check.PUBLISHED_HOSTS}
    for host, label in ORGANIZATIONS.items():
        if label in published_brands or re.search(rf"(?<!\w){re.escape(label)}(?!\w)", text, flags=re.IGNORECASE):
            found.add(host)
    for alias, host in ALIASES.items():
        if re.search(rf"(?<!\w){re.escape(alias)}(?!\w)", text, flags=re.IGNORECASE):
            found.add(host)
    return [{"name": ORGANIZATIONS[host], "website": "https://" + host} for host in sorted(found)[:6]]


def analyze_playbook(text, matches, domains, level, scenario):
    positive = [rule for rule, _ in matches if rule.points > 0]
    tactics = {rule.tactic for rule in positive}
    context_rules = {rule.pattern for rule, _ in matches}
    organizations = find_organizations(text, domains)
    if level == "uncertain" and scenario is None and not positive and context_rules & {PROMOTION_SMS, PROMOTION_SMS_MASKED}:
        masked = PROMOTION_SMS_MASKED in context_rules
        return {
            "case": None, "organizations": organizations,
            "review": {
                "title": "Khuyến mãi yêu cầu gửi SMS",
                "summary": (
                    "Tin nhắn quảng cáo ưu đãi và yêu cầu gửi SMS. Đầu số chưa đầy đủ nên cần kiểm tra lại cú pháp và cước."
                    if masked else
                    "Tin nhắn quảng cáo ưu đãi và yêu cầu gửi SMS. Cần đối chiếu đầu số và cước qua kênh chính thức."
                ),
                "actions": [
                    "Tự mở website hoặc ứng dụng của cửa hàng để tìm chương trình và xem thể lệ.",
                    "Đối chiếu đủ đầu số, cú pháp đăng ký và cước trước khi gửi SMS.",
                ],
            },
            "questions": [
                "Ưu đãi này có xuất hiện trên website hoặc ứng dụng chính thức của cửa hàng không?",
                "Đầu số đầy đủ và cú pháp trong thể lệ có khớp với tin nhắn mình nhận được không?",
                "Gửi một tin có mất phí hoặc đăng ký dịch vụ tính phí định kỳ không?",
            ],
        }
    order_signals = [(ORDER_TASK_SIGNALS[rule.pattern], quote) for rule, quote in matches
                     if rule.pattern in ORDER_TASK_SIGNALS]
    if order_signals and "credential_request" not in tactics:
        step, quote = max(order_signals, key=lambda item: item[0])
        followups = list(ORDER_TASK_FOLLOWUPS[step - 1:step + 2])
        return {
            "case": {
                "title": "Tuyển cộng tác viên chốt đơn nhận hoa hồng",
                "explanation": (
                    "Lời mời gắn việc xử lý đơn với thu nhập dễ kiếm. Nếu người tuyển yêu cầu ứng tiền, bạn đang "
                    "chịu rủi ro bằng tiền của mình cho một đơn hàng chưa được xác minh. Một khoản hoàn nhỏ hoặc "
                    "số dư trên màn hình có thể tạo lòng tin trước khi xuất hiện yêu cầu nạp thêm hay phí rút tiền."
                ),
                "step": step, "stages": list(ORDER_TASK_STAGES), "step_evidence": quote,
                "possible_next": followups[0], "next_steps": followups,
                "actions": [detail for _, detail in ORDER_TASK_ACTIONS],
                "action_items": [{"title": title, "detail": detail} for title, detail in ORDER_TASK_ACTIONS],
            },
            "organizations": organizations, "questions": ORDER_TASK_QUESTIONS,
        }
    if "credential_request" in tactics:
        kind = "credential"
    elif MISTAKEN_TRANSFER in context_rules:
        kind = "mistaken_transfer"
    elif CARD_TRANSACTION in context_rules:
        kind = "card_alert"
    elif LOAN_CONTEXT in context_rules:
        kind = "loan"
    elif DEBIT_DEADLINE in context_rules:
        kind = "service_fee"
    elif JOB_CONTEXT in context_rules:
        kind = "job_offer"
    else:
        kind = SCENARIOS.get(scenario.split(".")[0]) if scenario else None
    if not kind:
        return {"case": None, "organizations": organizations, "questions": []}
    title, explanation, prediction, actions, questions = CASES[kind]
    payment_requested = bool(positive and re.search(
        r"\b(?:chuyển\s+(?:tiền|ngay|gấp|trả)|thanh toán|(?:nộp|đóng|nạp)\s+(?:tiền|phí)|đặt cọc)\b", text, re.I,
    ))
    if "credential_request" in tactics or payment_requested:
        step = 3
    elif positive or (kind == "link" and domains) or (
        kind == "card_alert" and any(rule.context == CARD_TRANSACTION for rule, _ in matches)
    ):
        step = 2
    else:
        step = 1
    return {
        "case": {"title": title, "explanation": explanation, "step": step, "stages": list(STAGES),
                 "possible_next": prediction if level in {"medium", "high"} or step >= 2 else None,
                 "actions": actions},
        "organizations": organizations, "questions": questions,
    }
