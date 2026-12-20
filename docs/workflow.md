# Quy trình Git, phân công và kiểm thử

Kho mã nguồn: [DanhLent/edge-vibration-monitor](https://github.com/DanhLent/edge-vibration-monitor).

## Phân công thành viên

| Thành viên | Tài khoản GitHub | Phụ trách chính |
| --- | --- | --- |
| Lê Nguyễn Thành Danh | `@DanhLent` | Backend FastAPI/SQLite, MQTT, dashboard, CI và tích hợp |
| Nguyễn Tiến Đạt | `@nguyenngac214` | Firmware ESP32, lấy mẫu 1 kHz, sơ đồ mạch và mô phỏng Wokwi |
| Trần Minh Nhật | `@GreeenyB` | Dữ liệu, huấn luyện cây quyết định/FFT, xuất mã C và đối chiếu |

## Nhánh, Pull Request và quy ước commit

- Nhánh `main` bật bảo vệ nhánh: mọi thay đổi đi qua Pull Request, yêu cầu nhánh cập nhật với `origin/main` và đạt đủ 2 kiểm tra CI (`Baseline checks`, `Conventional commits`).
- Tiêu đề PR và các commit không phải merge tuân thủ **Conventional Commits** (`type(scope): summary`, với `type` thuộc `feat`, `fix`, `docs`, `test`, `refactor`, `perf`, `build`, `ci`, `chore`, `revert`).
- Không đẩy lên Git các dữ liệu thô riêng tư, cơ sở dữ liệu SQLite cục bộ, môi trường ảo, bộ đệm công cụ `.tools/` hoặc thông tin xác thực.

## Tái lập toàn bộ kiểm thử CI cục bộ

Phiên bản công cụ khớp CI: Python 3.12, Node 22, Arduino CLI 1.6.0, ESP32 core 4.0.0, PubSubClient 2.8.0 và ArduinoJson 7.4.3.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.lock
bash scripts/setup_arduino.sh
.venv/bin/python -m unittest discover -s tests -p 'test_*.py' -v
node scripts/check_dashboard.js
.venv/bin/python scripts/check_firmware.py --cli .tools/arduino-cli
.venv/bin/python scripts/check_commits.py --base origin/main
```

`scripts/setup_arduino.sh` chỉ cài công cụ vào thư mục cục bộ `.tools/`. Kiểm thử giao thức C/C++ tự đọc header `ArduinoJson` từ `.tools/` (hoặc qua biến `ARDUINOJSON_INCLUDE`). Bộ kiểm thử ML tách riêng xem tại [ml/README.md](../ml/README.md).
