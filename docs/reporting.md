# Quy ước đo đạc và lưu trữ minh chứng

Phụ trách: Danh (tổng hợp và lưu lượng/backend), Đạt (phần cứng/Wokwi), Nhật (đánh giá ML/FFT).

## Cấu trúc lưu trữ

- `deliverables/measurements/`: lưu các tệp CSV/JSON gọn nhẹ tổng hợp số liệu kiểm chứng mô hình, độ khớp C/Python, lưu lượng MQTT và thời gian chạy FFT.
- `deliverables/dashboard/`: lưu ảnh chụp và bản ghi kiểm chứng điều khiển đầu cuối trên giao diện web.
- `artifacts/` (nằm trong `.gitignore`): lưu nhật ký thô, cơ sở dữ liệu SQLite cục bộ, bản build nhị phân, môi trường ảo và tệp cấu hình riêng.

## Quy ước chỉ số đo

- **Lấy mẫu (`sampling.csv`):** định danh phiên, `source`/`mode`, `boot_id`/`window_id`, tần số danh định, số mẫu, độ dài/tần số đo thực tế, `missed_samples`, `sensor_ok`, mốc thời gian thiết bị và mốc nhận phía dịch vụ. Khoảng cách nhịp để trống qua ranh giới đổi chế độ hoặc khởi động lại.
- **Lệnh điều khiển (`commands.csv`):** mã lệnh, chế độ yêu cầu, thời điểm tạo/hết hạn/nhận ACK, kết quả và độ trễ vòng tròn `(updated - created) * 1000` (chỉ tính cho lệnh kết thúc `done`; lệnh lỗi hoặc hết hạn thống kê riêng).
- **Lưu lượng MQTT (`traffic.csv`):** chạy đối chứng cùng cấu trúc mạch, cùng tần số lấy mẫu 1 kHz và cùng lịch lệnh cho ba chế độ `EVM_PUBLISH_MODE` (`0` sự kiện, `1` định kỳ, `2` mẫu thô). Tổng byte là toàn bộ payload MQTT phía nhận (gồm cả `status`, `cmd`, `ack`, không tính tiêu đề TCP/Wi-Fi), chuẩn hóa theo thời lượng đồng hồ thiết bị; tỷ lệ giảm tính bằng `raw_Bps / event_Bps` và `% giảm = 100 × (1 − event_Bps / raw_Bps)`.
- **Đối chiếu và chất lượng ML:** luôn ghi rõ tập dữ liệu, phép chia, thứ tự lớp (`normal`, `imbalance`, `loose`), ma trận nhầm lẫn, Macro F1 so với mốc luôn `normal`, mã băm tệp C xuất ra và kết quả khớp trên cả điểm biên `float32`.

## Tái lập phép đo trên Wokwi

- Đo lưu lượng và kiểm chứng tích hợp với bản firmware ghép 2 cây C từ `ml/generated/`:
  ```bash
  .venv/bin/python -m scripts.e2_capture BINARY DIAGRAM OUTPUT --profile traffic --publish event|periodic|raw
  .venv/bin/python -m scripts.compare_e2_traffic RAW.json EVENT.json --periodic PERIODIC.json
  ```
- Thêm `--expect-model fft` hoặc `--expect-model baseline` cho kịch bản kiểm chứng FFT, `--web --button` để kiểm tra nút nhấn ảo trên trình duyệt (cần Chromium/Edge cùng `playwright-core`), hoặc `--wokwi-cli PATH --token-file FILE` khi chạy qua Wokwi CLI (giữ tệp token quyền `600` ngoài kho Git).
- Xuất lại CSV từ cơ sở dữ liệu của một phiên đo cục bộ bằng:
  ```bash
  .venv/bin/python -m scripts.export_measurements artifacts/wokwi/<run-id>
  ```
