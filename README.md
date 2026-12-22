# Giám sát và chẩn đoán rung động trên ESP32

Hệ thống giám sát rung động cho quạt và động cơ nhỏ, sử dụng ESP32 để xử lý tín hiệu và phân loại trạng thái ngay tại thiết bị. Đề tài xem xét ba trạng thái rung: bình thường, mất cân bằng và lỏng chân đế. Hệ thống được hiện thực và kiểm chứng trên Wokwi.

## Tổng quan hệ thống

- **Thiết bị:** thu mẫu gia tốc trục X từ MPU6050 ở tần số 1 kHz, xử lý theo cửa sổ một giây và hiển thị trạng thái bằng LED. Nút MODE cho phép thay đổi trạng thái rung mô phỏng.
- **Mô hình phân loại:** sử dụng cây quyết định có độ sâu tối đa 3, so sánh đặc trưng RMS/đỉnh với phương án bổ sung đặc trưng phổ FFT 1 000 điểm.
- **Truyền thông:** gửi dữ liệu qua MQTT khi trạng thái thay đổi và định kỳ; hỗ trợ lệnh đổi chế độ có xác nhận.
- **Dịch vụ và giao diện web:** sử dụng FastAPI và SQLite để tiếp nhận, lưu trữ dữ liệu, theo dõi trạng thái và gửi lệnh đến thiết bị.

## Mô phỏng và video demo

- [Mô phỏng trên Wokwi](https://wokwi.com/projects/483913758919446529)
- [Video demo](https://drive.google.com/file/d/1_UBqUA9swJbKaXoZ3x_MhnjY3cZ5e9YV/view?usp=sharing)

## Kết quả

Hai mô hình được đánh giá trên bộ dữ liệu rung động mô phỏng gồm 25 920 cửa sổ phân bố trong 60 ngày. Mỗi phương pháp chia dữ liệu sử dụng 7 776 cửa sổ kiểm tra.

| Chỉ tiêu | Mốc tham chiếu | Cây RMS/đỉnh | Cây tăng cường FFT |
| --- | ---: | ---: | ---: |
| Macro F1 – Chia theo thời gian | 0,2820 | 0,3557 | 0,7591 |
| Macro F1 – Chia ngẫu nhiên theo cụm | 0,2921 | 0,5331 | 0,7986 |
| Recall lớp lỏng chân đế (chia theo thời gian) | 0% | 0,09% | 100% |
| Mức khớp dự đoán C/Python | — | 100% | 100% |
| Hệ số giảm lưu lượng payload MQTT | — | 37,79 lần | 34,13 lần |

Mốc tham chiếu phân loại là mô hình luôn dự đoán trạng thái bình thường. Mức khớp C/Python được xác định trên các bộ vector kiểm thử Wokwi và QEMU ESP32; lưu lượng MQTT được so sánh với chế độ gửi mẫu thô tương ứng trên Wokwi.

## Cấu trúc dự án

```text
edge-vibration-monitor/
├── firmware/       # Mã nguồn ESP32 và sơ đồ mô phỏng
├── ml/             # Huấn luyện, đánh giá và xuất mô hình C
├── backend/        # Dịch vụ MQTT, API, lưu trữ và giao diện web
├── deliverables/   # Kết quả đo và minh chứng kiểm thử
├── docs/           # Tài liệu kỹ thuật
├── scripts/        # Công cụ biên dịch, xuất firmware và đo đạc
└── tests/          # Kiểm thử tự động
```

## Hướng dẫn sử dụng

### Chạy dịch vụ và mô phỏng

Tại thư mục gốc repository, sử dụng Python 3.12:

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.lock
.venv/bin/python -m backend.api
```

Mở giao diện web tại `http://127.0.0.1:8000` (tài liệu API tại `/docs`), sau đó khởi động dự án Wokwi ở liên kết trên. Dự án mô phỏng đã tích hợp hai mô hình được huấn luyện.

| Biến môi trường | Giá trị mặc định |
| --- | --- |
| `MQTT_HOST` | `test.mosquitto.org` |
| `MQTT_PORT` | `1883` |
| `DB_PATH` | `artifacts/iot.db` |
| `API_PORT` | `8000` |
| `COMMAND_TTL` | `15` (giây) |

### Xuất và biên dịch firmware

Hai mô hình đã huấn luyện nằm tại `ml/generated/model.c` và `ml/generated/fft_model.c`. Các tệp tương ứng trong `firmware/` là mô hình khung chờ dùng để kiểm thử cơ chế dự phòng. Sử dụng `--with-trained-models` để tích hợp mô hình thực mà không thay đổi firmware nguồn.

Xuất sketch gồm 17 tệp vào thư mục mới hoặc rỗng để tạo dự án ESP32 Arduino trên Wokwi:

```bash
.venv/bin/python scripts/check_firmware.py --with-trained-models --export-sketch artifacts/wokwi-sketch --skip-compile
```

Biên dịch cục bộ bằng Arduino CLI:

```bash
bash scripts/setup_arduino.sh
.venv/bin/python scripts/check_firmware.py --cli .tools/arduino-cli --with-trained-models
```

## Kiểm thử

Sau khi thiết lập môi trường Python, Node.js và Arduino CLI:

```bash
.venv/bin/python -m unittest discover -s tests -p 'test_*.py' -v
node scripts/check_dashboard.js
.venv/bin/python scripts/check_firmware.py --cli .tools/arduino-cli
```

Lệnh biên dịch cuối sử dụng cấu hình mô hình khung chờ để kiểm tra firmware mặc định.

## Tài liệu

- [Thiết kế phần cứng](docs/hardware.md) và [giao tiếp hệ thống](docs/interfaces.md)
- [Huấn luyện và xuất mô hình](ml/README.md)
- [Quy trình kiểm thử](docs/workflow.md)
- [Đánh giá mô hình và FFT](deliverables/measurements/th5-fft/README.md)
- [Đo lưu lượng cây cơ sở](deliverables/measurements/wokwi-th5-traffic/README.md) và [cây tăng cường FFT](deliverables/measurements/wokwi-fft/README.md)
- [Tổng hợp minh chứng](deliverables/README.md)

## Nhóm thực hiện

Nhóm N06:

| Thành viên | MSSV | Phụ trách chính |
| --- | --- | --- |
| Lê Nguyễn Thành Danh | 23520241 | Backend, MQTT, giao diện web, CI và tích hợp hệ thống |
| Nguyễn Tiến Đạt | 23520263 | Firmware ESP32, thu mẫu, thiết kế mạch và mô phỏng Wokwi |
| Trần Minh Nhật | 23521100 | Xử lý dữ liệu, huấn luyện mô hình, FFT, xuất mã C và đối chiếu kết quả |

## Nhật ký AI

Các công cụ AI được sử dụng để hỗ trợ phát triển mã nguồn, xây dựng kiểm thử, phân tích dữ liệu và hoàn thiện tài liệu. Phạm vi hỗ trợ và kết quả kiểm chứng được trình bày trong [nhật ký AI](docs/ai-log.md).
