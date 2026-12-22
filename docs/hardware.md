# Phần cứng, thu thập tín hiệu và mô phỏng Wokwi

Phụ trách: Đạt. Định nghĩa đặc trưng và cấu trúc bản tin JSON xem tại [đặc tả giao diện](interfaces.md).

## Sơ đồ kết nối

| Linh kiện | Kết nối trên ESP32 DevKit C v4 |
| --- | --- |
| MPU6050 | `SDA = GPIO 21`, `SCL = GPIO 22`, `VCC = 3.3 V`, `GND`, `AD0 = GND` (địa chỉ I2C `0x68`) |
| Nút nhấn `MODE` | `GPIO 18` nối `GND`; chế độ `INPUT_PULLUP`, chống dội 30 ms |
| LED Xanh / Vàng / Đỏ | `GPIO 25` / `GPIO 26` / `GPIO 27` qua 3 điện trở riêng `220 Ω` tới cực dương; cực âm nối `GND` |

Sơ đồ mạch Wokwi lưu tại `firmware/diagram.json` (đồng bộ trực tiếp với mạch hiển thị trong báo cáo và dự án Wokwi công khai). Màn hình OLED là tùy chọn mở rộng và chưa sử dụng trong bản hiện tại.

## Thu thập mẫu 1 kHz và chế độ mô phỏng

- **Đường đo vật lý (MPU6050):** Cấu hình thang đo `±4 g` (`8,192` LSB/g), tần số đầu ra `1 kHz`, bộ lọc thông thấp số gia tốc `184 Hz` và I2C `400 kHz`. Tác vụ lấy mẫu chuyên biệt trên nhân 1 nhận thông báo từ `esp_timer` mỗi `1 000 µs` và chỉ đọc 2 byte gia tốc trục X (`0x3B–0x3C`). Nếu đọc I2C thất bại, cửa sổ đang thu sẽ bị hủy bỏ.
- **Đường mô phỏng trên Wokwi (`EVM_USE_SYNTHETIC=true`):** Mỗi cửa sổ 1 giây dựng đủ `1 000` mẫu trên lưới thời gian ảo 1 kHz và chỉ thăm dò I2C của MPU6050 một lần mỗi cửa sổ để báo trạng thái sức khỏe cảm biến.
- **Ba dạng sóng kích thích tất định:** Gồm sóng cơ bản 25 Hz, hài bậc 2 (50 Hz) và xung thưa chu kỳ 200 mẫu (lượng tử hóa theo thang `8,192` LSB/g). Cặp đặc trưng RMS / đỉnh đã khử DC xấp xỉ:
  - `normal`: `0,095 g` / `0,252 g`
  - `imbalance`: `0,164 g` / `0,350 g`
  - `loose`: `0,133 g` / `0,326 g`
- **Điều khiển chế độ và LED:** Đổi chế độ qua nút nhấn `MODE` (chống dội 30 ms bằng `button.h`) hoặc lệnh MQTT `/cmd` sẽ hủy cửa sổ cũ đang dở. Ba LED phản ánh trực tiếp lớp dự đoán từ cây quyết định khi `samplingOk && window.modelReady`.

## Chế độ phát MQTT và cấu hình biên dịch

Mặc định (`EVM_PUBLISH_MODE=0`, chế độ Event): phát cửa sổ đầu tiên sau khi kết nối, phát ngay khi nhãn dự đoán thay đổi và gửi bản tin nhắc định kỳ mỗi 60 giây theo đồng hồ thiết bị (`FEATURE_HEARTBEAT_MS = 60000`). Bản tin `/status` phát độc lập với chu kỳ 5 giây (`STATUS_HEARTBEAT_MS = 5000`) và MQTT keepalive 20 giây. Đồng hồ SNTP tự khởi chạy sau khi kết nối Wi-Fi với 3 máy chủ NTP dự phòng.

Các macro cấu hình trong `firmware/config.h` (có thể ghi đè cục bộ bằng tệp `config.local.h` không theo dõi trên Git, dựa theo `config.local.h.example`):
- `EVM_PUBLISH_MODE`: `0` (sự kiện — mặc định), `1` (định kỳ 1 s), `2` (gửi mẫu thô — chỉ dùng cho thử nghiệm đối chứng lưu lượng; chia 1 000 mẫu `int16` little-endian thành 4 lô 250 mẫu, mỗi gói 517 byte gồm 8 B `boot_id` + 4 B `window_id` + 4 B `uptime_ms` + 1 B chỉ số lô + 500 B mẫu).
- `EVM_USE_SYNTHETIC`: `true` trên Wokwi; đặt `false` khi triển khai trên kit ESP32 + MPU6050 thật.
- `EVM_ENABLE_FFT` (`true`) và `EVM_USE_FFT_MODEL` (`true`): bật/tắt khối trích xuất phổ FFT và lựa chọn giữa cây FFT với cây RMS/đỉnh cơ sở.

## Mở rộng FFT 1 000 điểm trên ESP32

Thuật toán FFT hỗn hợp cơ số 2/5 trên đúng `1 000` mẫu (`firmware/fft.cpp`) tính phổ một phía trên khung 1 giây đã khử DC (cửa sổ chữ nhật), sau đó cộng công suất hai dải tần `20–30 Hz` (`p1x`) và `45–55 Hz` (`p2x`) theo hệ số `2/N²`.

Trên đường đo vật lý, tác vụ lấy mẫu giữ nguyên giá trị `int16_t` gốc (`rawX`) để tránh tràn số khi quy đổi ở `+4 g`, chỉ bàn giao sang bộ đệm đôi cho khối FFT khi cửa sổ đủ `1 000` mẫu, thời lượng nằm trong `1,000–1,002 s`, không phát sinh thêm `missed_samples` và không có khoảng cách giữa hai mẫu vượt quá `1,5 ms`. Nếu khung không đạt điều kiện, hệ thống giữ lại dự đoán từ cây cơ sở RMS/đỉnh (`applyBaselinePrediction()`) và đặt `spectrum = null`.

Kiểm tra sai số phổ với NumPy nằm tại `tests/fft/replay.py` (kết quả QEMU lưu ở [raw-feature-parity.json](../deliverables/measurements/wokwi-fft/raw-feature-parity.json)); phép đo định thời 1 kHz chạy độc lập không đọc I2C nằm tại `tests/fft/timer_benchmark.ino`.

## Triển khai trên Wokwi và phần cứng thật

- **Wokwi:** Dự án công khai tại https://wokwi.com/projects/483913758919446529 đã nạp đủ 17 tệp từ `firmware/` cùng hai cây C đã huấn luyện từ `ml/generated/{model.c,fft_model.c}`. Để tự xuất thư mục sketch 17 tệp đã tích hợp sẵn hai mô hình này, chạy `.venv/bin/python scripts/check_firmware.py --with-trained-models --export-sketch artifacts/wokwi-sketch --skip-compile`.
- **Kit phần cứng thật:** Sao chép `firmware/config.local.h.example` thành `firmware/config.local.h`, khai báo Wi-Fi/broker và đặt `EVM_USE_SYNTHETIC=false`, sau đó biên dịch lại. Hiệu năng thực tế trên động cơ vật lý và mức tiêu thụ năng lượng cần được đo kiểm riêng so với môi trường mô phỏng.
