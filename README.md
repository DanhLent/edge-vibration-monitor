# Giám sát và chẩn đoán rung động trên ESP32

Nút ESP32 lấy mẫu gia tốc trục X từ cảm biến MPU6050 ở tần số 1 kHz theo từng cửa sổ 1 giây, trích xuất đặc trưng miền thời gian và FFT 1 000 điểm hỗn hợp cơ số 2/5, rồi phân loại ba trạng thái (`normal`, `imbalance`, `loose`) bằng cây quyết định độ sâu tối đa 3 xuất ra mã C. Thiết bị điều khiển trực tiếp ba LED cảnh báo tại chỗ và trao đổi dữ liệu theo sự kiện cùng lệnh có xác nhận qua MQTT với dịch vụ FastAPI/SQLite và giao diện web.

## Liên kết

- **Mã nguồn GitHub:** https://github.com/DanhLent/edge-vibration-monitor
- **Mô phỏng Wokwi:** https://wokwi.com/projects/483913758919446529
- **Video demo (3–5 phút):** *Đang cập nhật*

## Kết quả chính

| Chỉ tiêu | Mốc tham chiếu | Cây RMS/đỉnh | Cây tăng cường FFT |
| --- | ---: | ---: | ---: |
| Macro F1 theo thời gian (bộ 60 ngày, 25 920 cửa sổ) | Luôn `normal` (`0,2820`) | `0,3557` | `0,7591` |
| Macro F1 ngẫu nhiên theo cụm (8 640 cụm 3 cửa sổ, không chồng lấn) | Luôn `normal` (`0,2921`) | `0,5331` | `0,7986` |
| Recall lớp lỏng chân đế trên tập thời gian (`1 080` cửa sổ) | `0 / 1 080` | `1 / 1 080` | `1 080 / 1 080` (`100%`) |
| Mức khớp dự đoán C so với Python (Wokwi & QEMU ESP32) | — | `100%` | `100%` |
| Giảm tốc độ payload MQTT so với gửi mẫu thô (Wokwi) | Bản chạy mẫu thô tương ứng | `37,79×` (`−97,35%`) | `34,13×` (`−97,07%`) |

Số liệu chi tiết: [đánh giá mô hình và FFT](deliverables/measurements/th5-fft/README.md), [lưu lượng cây cơ sở](deliverables/measurements/wokwi-th5-traffic/README.md), [lưu lượng và thời gian chạy FFT](deliverables/measurements/wokwi-fft/README.md), [quy trình huấn luyện và xuất mã C](ml/README.md).

## Phần cứng và kênh MQTT

- **Sơ đồ chân:** MPU6050 nối `SDA=GPIO 21`, `SCL=GPIO 22`, `AD0=GND` (`0x68`, I2C 400 kHz); nút `MODE` nối `GPIO 18` (`INPUT_PULLUP`); LED xanh/vàng/đỏ nối `GPIO 25/26/27` qua điện trở `220 Ω`.
- **Kênh MQTT** (tiền tố `ce339/N06/e2/esp32-01`):
  - `/telemetry` — QoS 0, không giữ (retain); dữ liệu đặc trưng và lớp dự đoán.
  - `/status` — bản tin trực tuyến giữ (retain) kèm di chúc LWT QoS 1.
  - `/cmd` — QoS 1, không giữ; lệnh đổi chế độ mô phỏng kèm hạn TTL 15 s.
  - `/ack` — QoS 0, không giữ; xác nhận thực thi theo mã lệnh.

Đặc tả đầy đủ lược đồ dữ liệu và tiêu chí phần cứng nằm tại [docs/interfaces.md](docs/interfaces.md) và [docs/hardware.md](docs/hardware.md).

## Cách chạy

1. **Chạy dịch vụ FastAPI và giao diện web** (yêu cầu Python 3.12; truy cập `http://127.0.0.1:8000` hoặc `/docs`):

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.lock
.venv/bin/python -m backend.api
```

Biến môi trường tùy chọn: `MQTT_HOST` (mặc định `test.mosquitto.org`), `MQTT_PORT` (`1883`), `DB_PATH` (`artifacts/iot.db`), `API_PORT` (`8000`), `COMMAND_TTL` (`15`).

2. **Nạp mô phỏng Wokwi:** Mở `firmware/sketch.ino`, `firmware/diagram.json` và `firmware/libraries.txt` trong dự án ESP32 Arduino trên Wokwi, hoặc biên dịch cục bộ bằng:

```bash
.venv/bin/python scripts/check_firmware.py --cli arduino-cli
```

3. **Chạy kiểm thử tự động** (xem thêm [docs/workflow.md](docs/workflow.md#reproduce-checks) và [ml/README.md](ml/README.md)):

```bash
.venv/bin/python -m unittest discover -s tests -p 'test_*.py' -v
node scripts/check_dashboard.js
.venv/bin/python scripts/check_firmware.py --cli arduino-cli
```

## Ghi chú

Trên nhánh `main` hiện tại, khối lấy mẫu `±4 g`, khử DC và FFT 1 000 điểm đã có trong `firmware/`, trong khi `firmware/model.c` và `firmware/fft_model.c` vẫn là khung chờ chưa tích hợp suy luận trực tiếp trên nhánh `main` (hai cây đã huấn luyện nằm tại `ml/generated/`). Bản mô phỏng công khai trên Wokwi đã tích hợp hai cây C xuất từ `ml/generated/{model.c,fft_model.c}`, trong khi `firmware/` trên nhánh `main` giữ khung chờ để bảo toàn bộ kiểm thử tự động và số đo tài nguyên trong báo cáo.

Thành viên: Lê Nguyễn Thành Danh, Nguyễn Tiến Đạt, Trần Minh Nhật.
