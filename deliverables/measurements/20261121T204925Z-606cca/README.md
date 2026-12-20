# Bản ghi chẩn đoán ngắn qua Wokwi CLI

Mã thư mục tính theo UTC; ngày thực tế tại `Asia/Ho_Chi_Minh` là 22/11/2026. Bản firmware ESP32 giữ nguyên được biên dịch cục bộ và chạy qua Wokwi CLI `0.29.1`. Ảnh chụp mã nguồn và công cụ: `da66910`; mã băm chi tiết nằm trong [manifest.json](manifest.json).

Phiên chẩn đoán này dùng tham số `--mode-seconds 1 --wall-timeout 300` để nằm gọn trong giới hạn kết nối API. Bản ghi **không** thay thế yêu cầu giữ tối thiểu 60 giây thiết bị cho mỗi chế độ. Lần chạy dài trước đó bị ngắt do giới hạn kết nối được lưu [tại đây](../20261121T203825Z-0af0d6/README.md).

| Hạng mục đo | Kết quả quan sát |
| --- | --- |
| Số cửa sổ duy nhất đã lưu | `15` (bao phủ `normal`, `imbalance`, `loose`) |
| Chuỗi lệnh REST tuần tự | `10/10` lệnh trả ACK `done` kèm cửa sổ chế độ mới |
| Dải độ trễ ACK ghi nhận trên dịch vụ | `871,833–1 180,456 ms` |
| Trung vị độ trễ ACK trên dịch vụ | `1 056,005 ms` |
| Bản tin / tải trọng nhận được ở bên quan sát | `48` / `9 176 B` |
| Dải tần số lấy mẫu đo được | `701,9880–1 000,4560 Hz` |
| Thời gian chạy thực (gồm bước biên dịch) | `146,914 s` |

Các tệp [sampling.csv](sampling.csv), [commands.csv](commands.csv) và [traffic.csv](traffic.csv) lưu số liệu giả lập đã kiểm lược đồ. Độ trễ tính bằng mốc dịch vụ nhận ACK trừ mốc tạo lệnh; tổng tải trọng gồm cả bản tin gửi lại/retain và chưa tính phần tiêu đề giao thức. Trạng thái sẵn sàng mô hình là `false` và mọi dự đoán là `null`; tên chế độ đầu vào không phải nhãn chẩn đoán.

Trạng thái phiên là `CAPTURED_PENDING_REVIEW` cho kịch bản rút ngắn. Số lần bỏ lỡ thông báo định thời vẫn tăng và cần được theo dõi thêm trong các phiên đo đầy đủ. Liên kết dự án web công khai và thao tác trên trình duyệt chưa được chạy trong phiên này; không đưa ra khẳng định về phần cứng thật, độ khớp ML, FFT hay giảm lưu lượng.

Chỉ các tệp CSV an toàn, thông tin truy vết và bản tóm tắt này được đưa vào kho mã nguồn. Nhật ký thô, cơ sở dữ liệu, bản build nhị phân và token riêng tư được giữ ngoài git.
