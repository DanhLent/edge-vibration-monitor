# Giám sát và chẩn đoán rung động trên ESP32

Nút ESP32 lấy mẫu gia tốc trục X từ cảm biến MPU6050 ở tần số 1 kHz theo từng cửa sổ 1 giây, trích xuất đặc trưng miền thời gian và FFT 1 000 điểm hỗn hợp cơ số 2/5, rồi phân loại ba trạng thái (`normal`, `imbalance`, `loose`) bằng cây quyết định độ sâu tối đa 3 xuất ra mã C. Thiết bị điều khiển trực tiếp ba LED cảnh báo tại chỗ và trao đổi dữ liệu theo sự kiện cùng lệnh có xác nhận qua MQTT với dịch vụ FastAPI/SQLite và giao diện web.

## Liên kết

- **Mã nguồn GitHub:** https://github.com/DanhLent/edge-vibration-monitor
- **Mô phỏng Wokwi:** https://wokwi.com/projects/483913758919446529
- **Video demo:** https://drive.google.com/file/d/1_UBqUA9swJbKaXoZ3x_MhnjY3cZ5e9YV/view?usp=sharing

## Kết quả chính

| Chỉ tiêu | Mốc tham chiếu | Cây RMS/đỉnh | Cây tăng cường FFT |
| --- | ---: | ---: | ---: |
| Macro F1 theo thời gian (tập kiểm tra `7 776` / tổng `25 920` cửa sổ, 60 ngày) | Luôn `normal` (`0,2820`) | `0,3557` | `0,7591` |
| Macro F1 ngẫu nhiên theo cụm (tập kiểm tra `7 776` cửa sổ từ `8 640` cụm 3 cửa sổ) | Luôn `normal` (`0,2921`) | `0,5331` | `0,7986` |
| Recall lớp lỏng chân đế trên tập thời gian (`1 080` cửa sổ) | `0 / 1 080` | `1 / 1 080` | `1 080 / 1 080` (`100%`) |
| Mức khớp dự đoán C so với Python (Wokwi & QEMU ESP32) | — | `100%` | `100%` |
| Giảm tốc độ payload MQTT so với gửi mẫu thô (Wokwi) | Bản chạy mẫu thô tương ứng | `37,79×` (`−97,35%`) | `34,13×` (`−97,07%`) |

Số liệu chi tiết: [đánh giá mô hình và FFT](deliverables/measurements/th5-fft/README.md), [lưu lượng cây cơ sở](deliverables/measurements/wokwi-th5-traffic/README.md), [lưu lượng và thời gian chạy FFT](deliverables/measurements/wokwi-fft/README.md), [quy trình huấn luyện và xuất mã C](ml/README.md).

## Cấu trúc kho mã nguồn

```text
edge-vibration-monitor/
├── firmware/       # Mã nguồn ESP32 (Arduino), sơ đồ Wokwi diagram.json và libraries.txt
├── ml/             # Huấn luyện cây quyết định, FFT, đối chiếu C/Python và 2 tệp C tại ml/generated/
├── backend/        # Dịch vụ FastAPI/SQLite, bộ giải mã MQTT và bảng điều khiển web
├── deliverables/   # Số liệu đo CSV/JSON và ảnh chụp kiểm chứng dashboard/Wokwi
├── docs/           # Đặc tả giao thức, phần cứng, mô hình và quy trình kiểm thử
├── scripts/        # Công cụ cài Arduino CLI, biên dịch kiểm thử và đo lưu lượng Wokwi
└── tests/          # Bộ kiểm thử tự động cho firmware, backend, MQTT và tài liệu
```

## Phần cứng và kênh MQTT

- **Sơ đồ chân:** MPU6050 nối `SDA=GPIO 21`, `SCL=GPIO 22`, `AD0=GND` (`0x68`, I2C 400 kHz); nút `MODE` nối `GPIO 18` (`INPUT_PULLUP`); LED xanh/vàng/đỏ nối `GPIO 25/26/27` qua điện trở `220 Ω`.
- **Kênh MQTT** (tiền tố `ce339/N06/e2/esp32-01`):
  - `/telemetry` — QoS 0, không retain; dữ liệu đặc trưng và lớp dự đoán.
  - `/status` — QoS 0, retain, kèm bản tin LWT (Last Will and Testament) QoS 1.
  - `/cmd` — QoS 1, không retain; lệnh đổi chế độ mô phỏng kèm TTL 15 s.
  - `/ack` — QoS 0, không retain; xác nhận thực thi theo mã lệnh.

Đặc tả đầy đủ lược đồ dữ liệu và tiêu chí phần cứng nằm tại [docs/interfaces.md](docs/interfaces.md) và [docs/hardware.md](docs/hardware.md).

## Cách chạy

1. **Chạy dịch vụ FastAPI và giao diện web** (yêu cầu Python 3.12; truy cập `http://127.0.0.1:8000` hoặc `/docs`):

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.lock
.venv/bin/python -m backend.api
```

Biến môi trường tùy chọn: `MQTT_HOST` (mặc định `test.mosquitto.org`), `MQTT_PORT` (`1883`), `DB_PATH` (`artifacts/iot.db`), `API_PORT` (`8000`), `COMMAND_TTL` (`15`).

2. **Chạy trên Wokwi hoặc biên dịch firmware cục bộ:**
   - Mở trực tiếp dự án mô phỏng công khai tại https://wokwi.com/projects/483913758919446529 (đã nạp đủ 17 tệp và tích hợp 2 cây C từ `ml/generated/`), hoặc tạo dự án ESP32 Arduino mới với toàn bộ 17 tệp trong `firmware/` (gồm `sketch.ino`, `diagram.json`, `libraries.txt` và 14 tệp `.h`/`.c`/`.cpp`, không chép `config.local.h.example`).
   - Biên dịch cục bộ bằng Arduino CLI (cài bộ công cụ cục bộ vào `.tools/` trước nếu máy chưa có):

```bash
bash scripts/setup_arduino.sh
.venv/bin/python scripts/check_firmware.py --cli .tools/arduino-cli
```

3. **Chạy kiểm thử tự động** (xem thêm [docs/workflow.md](docs/workflow.md) và [ml/README.md](ml/README.md)):

```bash
.venv/bin/python -m unittest discover -s tests -p 'test_*.py' -v
node scripts/check_dashboard.js
.venv/bin/python scripts/check_firmware.py --cli .tools/arduino-cli
```

## Ghi chú

Hai cây quyết định C đã huấn luyện được lưu tách biệt tại `ml/generated/{model.c,fft_model.c}` để dễ tái lập, đối chiếu SHA-256 và kiểm chứng độc lập với Python/scikit-learn; dự án Wokwi công khai đã tích hợp sẵn hai tệp này. Trong `firmware/`, nhánh `main` giữ hai tệp khung chờ mặc định nhằm đảm bảo bộ kiểm thử tự động biên dịch/tích hợp và số liệu tài nguyên (`RAM tĩnh 72 916 B`) luôn nhất quán với báo cáo.

## Nhóm thực hiện (CE339 — Nhóm N06)

- Lê Nguyễn Thành Danh — 23520241
- Nguyễn Tiến Đạt — 23520263
- Trần Minh Nhật — 23521100
