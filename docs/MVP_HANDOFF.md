# Bàn giao PayPause AI

Khi có `DASHSCOPE_API_KEY`, MVP gửi nội dung tin nhắn đã che số, URL và thông tin nhạy cảm nhận diện được cho Qwen4-Max, kể cả khi chưa khớp quy tắc. Qwen trả nhận định, lý do, câu hỏi kiểm chứng, hành động và kịch bản khi có căn cứ. Ứng dụng kiểm tra các đoạn trích và giữ kết quả từ nguồn đối chiếu. OCR và Whisper cục bộ chuyển ảnh hoặc âm thanh thành chữ. Đặt `CONTENT_MODELS_ENABLED=false` để thử riêng luồng quy tắc. Kết quả theo quy tắc vẫn hoạt động khi Qwen gián đoạn.

## Phần người dùng

Khi Qwen trả nhận định hợp lệ cho tin nhắn, điểm tham chiếu là 15 cho ít dấu hiệu, 30 cho cần xác minh, 50 cho đáng ngờ và 80 cho nguy cơ cao. Đáng ngờ và nguy cơ cao cần đoạn trích khớp nội dung. Điểm cuối cùng giữ tín hiệu mạnh hơn từ nguồn đối chiếu. Thang điểm này dùng để phân loại, không biểu thị xác suất lừa đảo.

| Đầu vào | Điểm vào | Nội dung cần nhìn thấy |
| --- | --- | --- |
| Tin nhắn | **Website → Tin nhắn** | Ngữ cảnh, dấu hiệu trong lời nhắn, mức rủi ro và câu hỏi kiểm chứng theo tình huống. |
| Ảnh chụp | **Website → Ảnh chụp** | **Kiểm tra ngay** dùng OCR cục bộ để đọc ảnh và đưa nội dung vào bộ quy tắc. |
| Website | **Website** | Hiển thị nhận định từ nội dung đã đọc và các nguồn đối chiếu, cùng ảnh chụp và thời gian kiểm tra nếu thu được. |
| Mã QR | **Website → Mã QR** hoặc **VietQR** | Loại QR, tên miền hoặc ngân hàng, tài khoản đã che và tình trạng xác minh. |
| Ghi âm | **Website → Ghi âm** | Phiên âm bằng Whisper. Có thể dán lời thoại và bấm kiểm tra ngay trong cùng tab khi cần. |
| Biên lai | **Website → Biên lai** | Ảnh gốc, vùng OCR, sai khác nén nếu có và trạng thái giao dịch cần xác minh. |

Kết quả ưu tiên **Việc cần làm ngay** và hiển thị bằng chứng trích được, câu hỏi tự kiểm chứng, bước ước tính trong kịch bản và tình huống có thể xảy ra tiếp theo nếu đủ dấu hiệu. Ví dụ, thông báo giao dịch VPBank kèm số gọi lại được xử lý như yêu cầu cần xác minh riêng trong ứng dụng.

Mẫu **khuyến mãi yêu cầu gửi SMS** trích lời ưu đãi và cú pháp gửi, nêu rõ khi đầu số có ký tự thay cho chữ số. Hướng dẫn kiểm chứng theo thể lệ và đối chiếu cước trước khi gửi. Khi chỉ có hai dấu hiệu ngữ cảnh này, kết quả giữ mức **Cần xác minh**.

Với **Đảo Vàng**, cổng URL đối chiếu đúng tên miền `km.vtmoney.vn` theo liên kết đã được Viettel Money công bố. Qwen nhận tên miền và thông tin thể lệ đã đối chiếu. Giao diện dẫn về bài công bố, trong đó phiên năm 2023 được đánh dấu đã kết thúc. Kết quả xác minh tên miền có phạm vi riêng với số gửi, đích cuối của URL và hiệu lực của lời mời. [Thể lệ Đảo Vàng trên Viettel Money](https://viettelmoney.vn/daovang2023/)

Ca **tuyển cộng tác viên chốt đơn** có kịch bản 5 bước. Chỉ lời hứa hoa hồng theo ngày thì hiện bước 1 và cần xác minh. Khi nội dung có yêu cầu ứng vốn, kết quả đánh dấu bước 3 và dẫn đúng đoạn đó. Sau mỗi bước, phần **Có thể xảy ra tiếp theo** hiển thị các tình huống thường gặp để người dùng nhận biết. [Cảnh báo của Trường Cao đẳng Cảnh sát Nhân dân I](https://cdcsnd1.bocongan.gov.vn/print/10722/nhan-dien-cac-thu-doan-lua-dao-truc-tuyen)

Nút **Gọi 156 để phản ánh cuộc gọi** xuất hiện cạnh các lựa chọn báo cáo khi có dấu hiệu rủi ro rõ. Nếu đã chuyển tiền, phần hướng dẫn ưu tiên liên hệ ngân hàng hoặc ví qua ứng dụng chính thức và giữ chứng từ. [Hướng dẫn phản ánh cuộc gọi qua 156](https://xaydungchinhsach.chinhphu.vn/tu-1-11-trien-khai-thi-diem-tong-dai-156-ngan-chan-cuoc-goi-rac-cuoc-goi-co-dau-hieu-lua-dao-119221101101643008.htm)

**Hỏi người thân** tạo liên kết tóm tắt có hiệu lực 24 giờ. **Gửi báo cáo ẩn danh** nhận kết quả có bằng chứng và mức rủi ro trung bình hoặc cao, đưa tín hiệu đã lọc vào hàng chờ chuyên viên duyệt. Hồ sơ chỉ lưu dấu hiệu và mã đối chiếu, bỏ nội dung gốc và danh tính tài khoản.

**Tra cứu địa điểm** tự điền tên tổ chức khi khớp danh mục chính thức. Có thể sửa tên hoặc thêm địa phương, mở Google Maps và đối chiếu website của tổ chức. Để nhúng bản đồ trong trang, bật Maps Embed API cho khóa giới hạn tên miền, đặt `NEXT_PUBLIC_GOOGLE_MAPS_EMBED_KEY` trong `apps/web/.env.local` rồi build lại web. Bản đồ nhận tên địa điểm sau khi người dùng bấm mở. [Google Maps Embed API](https://developers.google.com/maps/documentation/embed/embedding-map)

### Demo kiểm tra trước khi xác nhận cho người dùng MoMo

1. Từ trang chủ hoặc trang **Website**, mở **Đang chờ nhận tiền? Kiểm tra mã QR** (`/truoc-khi-xac-nhan`). Chọn **Thử tình huống hoàn tiền** rồi bấm **Kiểm tra ngay** để thấy cảnh báo chuyển đi 500.000 ₫ từ dữ liệu giả lập. Màn hình demo hoạt động trong PayPause.
2. Để thử đọc ảnh thật, chọn mục đích giao dịch và tải ảnh PNG/JPEG chứa mã VietQR. OCR cục bộ đọc lời nhắn trong ảnh. Nếu chữ khó đọc, kết quả giải mã VietQR vẫn được giữ để đối chiếu. Có thể dán thêm tin nhắn.
3. Mở **Dừng để xác minh**. **Hỏi người thân** hiển thị trước nội dung người nhận sẽ thấy, gồm mức rủi ro và bản tóm tắt, rồi mới cho chia sẻ liên kết 24 giờ. Với ảnh tải lên, người dùng đăng nhập và chủ động chọn **Báo cáo cho PayPause** để đưa tín hiệu vào bàn làm việc chuyên viên. Mục **Tôi đã chuyển tiền** dẫn đến kênh hỗ trợ và báo cáo của MoMo.

[Kế hoạch triển khai và chỉ số](PLAN.md#kiểm-tra-trước-khi-xác-nhận-cho-người-dùng-momo) · [Phiếu kiểm thử với người dùng](USER_TESTS.md#kiểm-thử-quyết-định-trước-khi-xác-nhận)

### Demo phát hiện sớm website mạo danh MoMo

1. Đăng nhập **Vận hành**, mở **Phát hiện website mạo danh MoMo** → **Nhập ứng viên** → **Dùng tên miền mẫu** → **Thêm vào hàng duyệt**. Hồ sơ `momo-hoan-tien.example` xuất hiện từ nguồn CT ở trạng thái **Cần xác minh**. Đây là dữ liệu giả lập.
2. Trong hồ sơ, mở **Đối chiếu HTML đã thu thập**, chọn **Dùng dữ liệu giả lập**, rồi bấm **Đối chiếu bằng chứng**. Mở phần bằng chứng để xác nhận trang dùng tên MoMo trong tiêu đề và có ô mã xác thực trước khi chọn **Duyệt cảnh báo MoMo**.
3. Dán `https://momo-hoan-tien.example/` trong **Website** hoặc trong mục dán nội dung ở **VietQR**. PayPause hiển thị cảnh báo chuyên viên và lối vào Trợ giúp MoMo. Luồng **Kiểm tra trước khi xác nhận** cũng tra cùng hồ sơ nếu ảnh hoặc QR chứa tên miền đã duyệt. Dữ liệu mẫu không cần mở website.
4. Tại **Đã duyệt**, chọn **Xuất hồ sơ** để lấy bằng chứng JSON và lịch sử quyết định, hoặc **Rút cảnh báo** rồi kiểm tra lại. Cảnh báo tự hết hiệu lực sau 30 ngày và chỉ áp dụng cho đúng hostname đã duyệt.

Danh sách nhận năm loại nguồn. Nhật ký chứng chỉ và dữ liệu bên ngoài được nhập theo lô đã xuất từ nguồn được phép. [Cấu hình và nhập lô](../infra/deploy/README.md#nhập-ứng-viên-website-mạo-danh) · [Kế hoạch phát hiện chủ động](PLAN.md#phát-hiện-chủ-động-website-mạo-danh-momo)

## Cuộc gọi và siêu dữ liệu

- Mở **Cuộc gọi** tại `/cuoc-goi`, chọn một trong ba mô phỏng xin mã xác minh, đòi thẻ quà tặng hoặc dọa kiện. Bấm **Bắt đầu mô phỏng** rồi **Tiếp tục nghe** để thấy PayPause chấm từng lượt. Sau đó chọn cách xử lý để nhận phản hồi. Các lượt dùng lời thoại giả lập.
- **Nghe qua micro** cần localhost hoặc HTTPS và quyền micro. PayPause gửi các đoạn ngắn cho Whisper cục bộ trên máy chủ ứng dụng để phiên âm. Khi điểm đạt 60/100, trang phát âm báo nếu đã bật và hiển thị hành động xác minh. Phiên kéo dài tối đa 2 phút. Nguồn âm thanh là micro được cấp quyền trong trang. Cài đặt Whisper dùng `WHISPER_COMMAND` và `WHISPER_MODEL_PATH`. [Cấu hình Whisper](../infra/deploy/README.md#bật-nhận-dạng-ghi-âm-ở-staging)
- Nút **Hỏi người thân** cho xem trước tóm tắt và tạo liên kết 24 giờ. **Soạn SMS** mở ứng dụng nhắn tin của thiết bị, nơi người dùng chọn người nhận và bấm gửi. Liên kết từ localhost chỉ mở được trên máy đang chạy bản demo.
- **Siêu dữ liệu** hỗ trợ SMS tự nhập, header email, ảnh gốc và số liệu hội thoại do người dùng cung cấp. Email hiển thị kết quả SPF, DKIM, DMARC ghi trong header với trạng thái **Chưa xác minh**. Ảnh trả một số trường EXIF, giữ dữ liệu như GPS và tác giả ngoài kết quả. Phiên micro đối chiếu số điện thoại băm với hồ sơ đã duyệt và hiển thị thời lượng, số lần gọi do người dùng nhập.
- Website hiện tuổi miền, đối chiếu thương hiệu và tình trạng DNS/TLS nếu bộ đọc công khai đã kết nối thành công. Tab QR dùng kết quả giải mã hiện có để đối chiếu tên miền, người nhận và số tiền. Những tín hiệu riêng lẻ chỉ là dữ kiện để kiểm chứng.

## Phần vận hành

1. Mở **Vận hành** bằng tài khoản ops. Tổng quan hiển thị số báo cáo và quyết định trong 24 giờ, cùng số hồ sơ đang chờ hoặc đã duyệt. Mục **Cấu hình hệ thống** cho biết phiên bản API, prompt, kho tri thức và các dịch vụ đã bật. Trạng thái cấu hình cần được kiểm chứng thêm bằng một lượt thử thực tế.
2. Mở chiến dịch và chọn nút trên đồ thị để xem các thực thể đã ẩn danh. Cạnh giữa thực thể và đầu vào ghi số báo cáo có cả hai dữ kiện, kèm thời điểm gần nhất trong các báo cáo đã đọc.
3. Mở **Gán nhãn báo cáo**, chọn *Lừa đảo*, *Hợp lệ*, *Cần xác minh* hoặc *Rút nhãn*, rồi xem lịch sử. Lưu nhãn và duyệt chiến dịch là hai thao tác độc lập. Với hồ sơ chờ duyệt có ít nhất hai báo cáo, chuyên viên có thể tách một báo cáo và mang theo lịch sử nhãn. Nếu bản ghi đã đổi ở phiên khác, tải lại trước khi sửa tiếp.
4. Mở **Cảnh báo theo kênh**. Cảnh báo web xuất hiện khi một lần phân tích khớp thực thể của chiến dịch đã duyệt. Mẫu in-app, email, SMS và nội bộ có thể xem trong hồ sơ. Trạng thái biên lai là `unverified` đến khi có nguồn giao dịch được cấp quyền.
5. API `GET /v1/ops/feedback/samples` xuất mẫu tín hiệu có nhãn mới nhất là `scam` hoặc `legit`, dùng `next_cursor` với tham số `after` để lấy trang tiếp. `group_id` là chiến dịch hiện tại, dùng để giữ cùng chiến dịch trong một tập. Bản xuất gồm mã mẫu, nhóm, nhãn, phiên bản nhãn và tín hiệu. Khi người dùng xóa báo cáo, lịch sử nhãn tương ứng cũng được xóa. Việc dùng nội dung gốc cho huấn luyện cần theo quyền riêng của dataset.

## Đo chất lượng và quay lui

- Chạy `python eval/tools/rehearse_ops.py --out eval/generated/ops-rehearsal.json` để thử API với 5 chiến dịch tổng hợp, mỗi chiến dịch 8 báo cáo. Phép đo này ghi thời gian API của từng lượt gán nhãn và duyệt.
- Dùng `eval/tools/release_manifest.py record` và `verify` với cùng dataset, báo cáo và trọng số. Dùng `--artifact` lặp lại khi có nhiều tệp. Manifest ghi checksum, phiên bản Git, model, prompt và kết quả từng cổng. Quy trình giữ bản phát hành trước để quay lui. [Hướng dẫn môi trường và quay lui](../infra/deploy/README.md)
- Các thẻ hướng dẫn G1–G5 và Black Friday lấy từ nội dung đã rà. API trả mã, phiên bản và liên kết nguồn. Chủ sở hữu nội dung là nhóm QA sản phẩm. [Nguyên tắc của Vietcombank](https://www.vietcombank.com.vn/vi-VN/KHCN/Danh-sach-nguyen-tac-GDAT/) · [Hướng dẫn MoMo](https://www.momo.vn/hoi-dap/nhan-biet-dau-hieu-lua-dao-nhu-the-nao) · [Hướng dẫn mua sắm dịp lễ của FTC](https://consumer.ftc.gov/consumer-alerts/2025/11/how-avoid-online-shopping-scam-holiday-season)

## Đối chiếu 15 bước

| Bước | Đã có trong MVP | Điều kiện nghiệm thu còn mở |
| --- | --- | --- |
| 1 · Hợp đồng | Hai hành trình, sáu kênh, phân quyền và schema API | |
| 2 · Môi trường | SQLite, Compose PostgreSQL, migration và harness | Xác nhận cấu hình môi trường từ xa |
| 3 · Bảo mật | Chuẩn hóa URL, đối chiếu nguồn, xác thực và che dữ liệu | Safe Browsing thật và kiểm tra egress ở môi trường đích |
| 4 · Dữ liệu và nội dung | Mẫu tổng hợp, bộ SMS độc lập, bộ lọc trùng và thẻ tri thức có nguồn | Khóa holdout đại diện đa kênh, có quyền sử dụng |
| 5 · Sáu đầu vào | Web và API cho tin nhắn, ảnh, website, QR, ghi âm và biên lai | |
| 6 · Nhận diện chuyên biệt | Dùng các quy tắc theo ngữ cảnh, kiểm tra URL và nguồn đối chiếu | Kiểm chứng độ phủ trên holdout theo từng tác vụ |
| 7 · Kiểm định nghe nhìn | OCR, Whisper và vùng bằng chứng biên lai | Dữ liệu ASR giọng vùng miền, ảnh nén và vùng chỉnh sửa có nhãn |
| 8 · Định tuyến và truy xuất | Quy tắc, thẻ G1–G5 và câu hỏi theo tình huống | Đo tỷ lệ cảnh báo nhầm và độ trễ trên tập đại diện |
| 9 · Đồ thị | Gom và tách báo cáo, xem quan hệ theo báo cáo, kênh và thời điểm | Đo gộp/tách nhầm và hiệu chuẩn có holdout |
| 10 · Workspace | Supervisor, sáu agent, tổng quan 24 giờ, bộ lọc và duyệt theo phiên bản | Đo hiệu quả thao tác với chuyên viên thật |
| 11 · Cảnh báo | Cảnh báo web sau duyệt, mẫu nội dung bốn kênh và trạng thái `unverified` | Quyền đối tác gửi cảnh báo và xác minh giao dịch |
| 12 · Phản hồi | Nhãn từng báo cáo, lịch sử, rút nhãn và xuất tín hiệu có phiên bản | Nhãn vùng/chữ/lời nói trên tập dữ liệu được phép |
| 13 · Phiên bản | Manifest checksum, báo cáo cổng chất lượng, endpoint cấu hình | Thử chuyển phiên bản ở môi trường đích |
| 14 · Nghiệm thu | Diễn tập API 5 chiến dịch, 40 báo cáo và kịch bản 9 ca thử | Holdout đạt ngưỡng và ít nhất 10 người dùng thực hiện thử |
| 15 · Triển khai | Runbook, Docker, migration, `/health` và `/ready` | URL phát hành, người trực và xác minh giám sát trên môi trường đích |

[Kế hoạch chi tiết](PLAN.md#kế-hoạch-xây-dựng-từng-bước) · [Kịch bản người dùng thử](USER_TESTS.md#kịch-bản-nghiệm-thu-bản-nâng-cấp) · [Tiến độ và số đo](STATUS.md)
