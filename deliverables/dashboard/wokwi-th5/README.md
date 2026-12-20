# Kiểm chứng điều khiển giao diện web (bản RMS/đỉnh)

Ghi nhận ngày 27/11/2026 trên trình duyệt cục bộ khi dịch vụ FastAPI kết nối tới máy môi giới MQTT công cộng và nút ESP32 chạy mô phỏng trên Wokwi. Thao tác `Apply` đã chuyển tín hiệu đầu vào giả lập sang chế độ `imbalance`. Dịch vụ ghi nhận ACK `done` sau `0,993 s` và thiết bị phát cửa sổ mới hơn trong cùng lần khởi động kèm nhãn dự đoán `imbalance`. Biểu đồ hiển thị chuỗi giá trị RMS đã nhận.

- [Ảnh chụp giao diện](dashboard.png)
- [Bản ghi và mã băm firmware](summary.json)

Ảnh chụp phản ánh một kịch bản giả lập đã hiệu chuẩn. Xem [báo cáo đo lưu lượng](../../measurements/wokwi-th5-traffic/README.md) cho các phiên chạy dài hơn.
