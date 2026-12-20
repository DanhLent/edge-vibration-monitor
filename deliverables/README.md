# Minh chứng kết quả thực nghiệm

## Kết quả mô hình và mô phỏng Wokwi

| Nhóm minh chứng | Tệp chi tiết |
| --- | --- |
| Đánh giá mô hình trên bộ dữ liệu rung động mô phỏng và đối chiếu ESP32 | [Cây RMS/đỉnh](measurements/th5-model/README.md), [Cây tăng cường FFT](measurements/th5-fft/README.md) |
| Đo mạch mô phỏng Wokwi, lưu lượng MQTT và thời gian chạy | [Bản RMS/đỉnh](measurements/wokwi-th5-traffic/README.md), [Bản FFT](measurements/wokwi-fft/README.md) |
| Kiểm chứng điều khiển và dữ liệu trên giao diện web | [Bản ghi RMS/đỉnh](dashboard/wokwi-th5/README.md), [Bản ghi FFT](dashboard/wokwi-fft/README.md) |

## Các bản ghi CLI giai đoạn đầu

- [20261121T203825Z-0af0d6](measurements/20261121T203825Z-0af0d6/README.md) ghi nhận dữ liệu giả lập và 1 lệnh đổi chế độ thành công trên bản firmware khởi đầu (dừng do chạm giới hạn kết nối 5 phút của CLI).
- [20261121T204925Z-606cca](measurements/20261121T204925Z-606cca/README.md) ghi nhận 3 chế độ và 10/10 lệnh thành công theo lịch rút ngắn 1 giây mỗi chế độ (không thay thế yêu cầu giữ 60 giây).

Thư mục `measurements/` lưu các tệp CSV/JSON gọn nhẹ, `reports/` dùng cho PDF báo cáo và `slides/` dùng cho bộ trình chiếu. Xem quy ước lưu trữ tại [docs/reporting.md](../docs/reporting.md).
