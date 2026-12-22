# Nhật ký AI – Nguyễn Tiến Đạt

## 20/12/2026 – Firmware và kiểm thử

Sử dụng Antigravity để hỗ trợ tích hợp và hiệu chỉnh firmware từ bản tham chiếu của Danh:

- Giữ mô hình C khung chờ và sơ đồ mạch tương thích với bộ kiểm thử.
- Truyền trực tiếp giá trị gia tốc nguyên `int16_t rawX` vào khung FFT để tránh tràn khi chuyển đổi tại +4 g.
- Dùng chung `applyBaselinePrediction()` cho đường thu mẫu và đường mô phỏng, bảo đảm cơ chế dự phòng khi FFT bị tắt, mô hình chưa sẵn sàng hoặc khung dữ liệu không hợp lệ.
- Ghi nhận chỉ số lô dữ liệu khi gửi MQTT thất bại.
- Bổ sung kiểm thử mô hình FFT khung chờ và định dạng telemetry phiên bản 2.

Kiểm chứng cục bộ trên Windows với Python 3.12, GCC 16.2.0, Node.js 22.24.0 và Arduino CLI 1.6.0 (ESP32 core 4.0.0, PubSubClient 2.8.0, ArduinoJson 7.4.3).

Tại thời điểm ghi nhật ký, các số liệu Wokwi/QEMU công bố vẫn lấy từ lượt đo tham chiếu của Danh. Chưa thực hiện lại toàn bộ kiểm thử Wokwi web, phép thử 60 giây mỗi chế độ trên firmware cập nhật và kiểm chứng trên phần cứng vật lý.
