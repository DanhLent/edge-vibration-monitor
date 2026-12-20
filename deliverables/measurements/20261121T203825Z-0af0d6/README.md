# Bản ghi tích hợp Wokwi CLI sơ bộ (bị dừng giữa chừng)

Mã thư mục tính theo UTC; ngày thực tế tại `Asia/Ho_Chi_Minh` là 22/11/2026. Bản firmware ESP32 giữ nguyên được biên dịch cục bộ và chạy qua Wokwi CLI `0.29.1`. Ảnh chụp mã nguồn: `c632512`; đầy đủ mã băm mã nguồn, bản build và công cụ nằm trong [manifest.json](manifest.json).

Đây là dữ liệu giả lập sơ bộ ở chế độ `normal` (đơn vị `g`). Trạng thái sẵn sàng mô hình là `false` và mọi dự đoán đều là `null`. Bản ghi này không đưa ra bất kỳ khẳng định nào về phần cứng thật, mô hình đã huấn luyện, FFT hay giảm lưu lượng.

| Hạng mục đo | Kết quả quan sát |
| --- | --- |
| Số cửa sổ duy nhất đã lưu | `37` (toàn bộ đầu vào `normal`) |
| Khoảng cách giữa lần hoàn tất đầu và cuối | `36,017 s` |
| Dải tần số lấy mẫu đo được | `696,9847–1 000,479 Hz` |
| Số thông báo định thời bỏ lỡ cộng dồn cuối phiên | `331` |
| Số lệnh thành công | `1` trong lịch `10` lệnh yêu cầu |
| Độ trễ ACK ghi nhận trên dịch vụ | `1 931,258 ms` |
| Bản tin / tải trọng nhận được ở bên quan sát | `46` / `13 753 B` (gồm `status`, `cmd`, `ack`) |
| Thời gian chạy thực sau khi khởi động CLI | `308,541 s` |

Các tệp [sampling.csv](sampling.csv), [commands.csv](commands.csv) và [traffic.csv](traffic.csv) tuân thủ quy ước tại [docs/reporting.md](../../../docs/reporting.md). Nhịp nhận phía máy chủ khác với thời gian chạy thiết bị; tổng tải trọng chưa tính phần tiêu đề MQTT/TCP/Wi-Fi. Độ trễ lệnh tính bằng mốc cập nhật trừ mốc tạo trong cơ sở dữ liệu dịch vụ.

Phiên chạy bị ngắt do chạm giới hạn kết nối 5 phút của Wokwi CLI trước khi đạt 60 giây thiết bị hoặc hoàn tất các chế độ/lệnh còn lại (`BLOCKED`). Hướng xử lý tiếp theo là rà soát thông lượng mô phỏng và tình trạng trễ thông báo định thời để đáp ứng dải lấy mẫu yêu cầu.

Trình soạn web đã nhận các tệp phụ nhưng bị kẹt tại hộp thoại xác nhận khi ghi đè tệp khởi tạo, nên chưa xác minh được liên kết web công khai tương ứng. Phiên điều hướng giao diện web diễn ra sau khi backend dừng nên bị từ chối kết nối. Bản ghi chỉ công bố CSV giả lập đã kiểm lược đồ và thông tin truy vết an toàn; nhật ký thô, SQLite, tệp nhị phân và token riêng tư được giữ ngoài git.
