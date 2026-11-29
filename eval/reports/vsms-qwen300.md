# Benchmark PayPause trên 300 SMS tiếng Việt

Đã đánh giá cùng 300 mẫu qua API `/v1/analyze` ở hai chế độ. Cấu hình Qwen dùng `qwen4-max`, prompt `signals-v15`. Tập đánh giá gồm 188 tin hợp lệ và 112 tin rác/lừa đảo. Nhãn dương của nguồn gộp cả tin rác và lừa đảo. [Bộ dữ liệu VSMS, CC BY 4.0](https://huggingface.co/datasets/trannguyenthaituan/vietnamese_sms_dataset)

## Ngưỡng cảnh báo từ Đáng ngờ trở lên

| Chỉ số | Quy tắc | PayPause + Qwen |
| --- | ---: | ---: |
| Accuracy | 66,7% | **86,0%** |
| Precision | 65,8% | **85,0%** |
| Recall | 22,3% | **75,9%** |
| F1 | 33,3% | **80,2%** |
| Tỷ lệ báo nhầm trên tin hợp lệ | 6,9% | 8,0% |
| Độ trễ p50 | 0,014 giây | 4,10 giây |
| Độ trễ p95 | 0,021 giây | 6,84 giây |

Qwen nâng số tin rác/lừa đảo được cảnh báo từ 25 lên 85 trên 112. Có 15/188 tin hợp lệ bị báo nhầm. Trong 27 tin rác/lừa đảo dưới ngưỡng cảnh báo, 23 tin ở mức **Cần xác minh** và 4 tin ở mức **Ít dấu hiệu**.

| Nhãn nguồn | Ít dấu hiệu | Cần xác minh | Đáng ngờ | Nguy cơ cao |
| --- | ---: | ---: | ---: | ---: |
| Hợp lệ | 36 | 137 | 15 | 0 |
| Rác/lừa đảo | 4 | 23 | 47 | 38 |

Nếu coi **Cần xác minh** là cảnh báo, Qwen đạt recall **96,4%** và tỷ lệ báo nhầm **80,9%**. Ngưỡng này làm tăng đáng kể số tin hợp lệ bị yêu cầu xem lại. So với mốc của repo, ngưỡng **Đáng ngờ/Nguy cơ cao** đạt yêu cầu báo nhầm ≤ 10%. Recall và độ trễ p95 còn cách các mốc 90% và 6 giây.

## Phạm vi và khả năng tái lập

- Bản nguồn `a90e2bd7e8df2376939658075ba8094dcee488ad`. Tập test gốc 597 dòng, còn 536 sau khi lọc trùng chính xác và nhãn mâu thuẫn. Lấy toàn bộ 112 mẫu dương và chọn ngẫu nhiên 188 mẫu âm với seed 42. Hai lượt có cùng 300 ID mẫu.
- Cả hai lượt dùng cơ sở dữ liệu tạm, tắt Safe Browsing, RDAP và FraudURL và dùng quy tắc kiểm tra tên miền hiện có. Lượt Qwen gửi được 300 yêu cầu phân tích đến API ứng dụng, 297 kết quả ghi nhận Qwen và 3 kết quả dùng quy tắc. Có 266 kết quả hiển thị phần giải thích của Qwen và 0 lỗi HTTP. Độ trễ đo từ TestClient với 10 tác vụ đồng thời ở lượt Qwen và 4 ở lượt quy tắc.
- Tập đo gộp spam và lừa đảo, có tỷ lệ mẫu dương cao hơn tập test đã lọc. Số đo phản ánh mẫu này. Một số mẫu liên quan các họ tin FPT Shop và VPBank đã được thử trong quá trình phát triển. Bỏ bốn mẫu nhận diện được thuộc hai họ đó, Qwen đạt recall 76,9% và F1 80,6% trên 296 mẫu.
- Không huấn luyện hay chỉnh prompt trong lượt đo. Kết quả tóm tắt và JSONL theo ID nằm trong `eval/generated/vsms-qwen300-run1/`. Tệp CSV nguồn và manifest kiểm tra checksum nằm trong `eval/generated/vsms-qwen300-source/`.

[Lệnh tái lập benchmark](../README.md#benchmark-qwen4-max-trên-300-sms)
