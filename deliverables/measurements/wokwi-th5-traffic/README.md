# So sánh lưu lượng MQTT trên Wokwi (thô, định kỳ và theo sự kiện)

Ghi nhận ngày 27/11/2026 trên cùng mạch ESP32, lưới lấy mẫu trục X giả lập 1 kHz và cùng lịch lệnh điều khiển, với khoảng đo tối thiểu `82 s` thiết bị mô phỏng. Mỗi phiên dùng một định danh thiết bị riêng để tránh lẫn gói trên máy môi giới công cộng và lưu kèm mã băm bản nhị phân. Một lệnh khởi động đưa thiết bị về `normal` trước khi bắt đầu đo, sau đó lần lượt chuyển sang `imbalance` và `loose`.

| Chế độ gửi | Thời lượng thiết bị (s) | Số bản tin nhận | Tổng tải trọng nhận (B) |
| --- | ---: | ---: | ---: |
| Lô mẫu thô 16-bit | `82,855` | `346` | `171 019` |
| Đặc trưng định kỳ | `82,649` | `103` | `30 810` |
| Đổi lớp dự đoán + bản tin 60 s | `82,893` | `25` | `4 527` |

Chuẩn hóa theo thời lượng thiết bị cho tỷ lệ giảm **`37,79×`** từ mẫu thô sang sự kiện (**giảm `97,35%`** tải trọng). Bên nhận sự kiện thu được đúng lần chuyển sang `imbalance`, lần chuyển sang `loose` và bản tin nhắc lại `loose` sau đúng `60 s` thiết bị. Phiên gửi thô nhận được `324` lô mẫu phân biệt. Tổng số đã gồm `status`, `cmd`, `ack` nhưng loại trừ gói phát lại do retain và phần tiêu đề giao thức. Số liệu phản ánh kết quả chạy mô phỏng trên Wokwi.

[CSV kết quả](traffic.csv) · [Raw](raw.json) · [Định kỳ](periodic.json) · [Sự kiện](event.json)

Phiên kiểm tra mạch riêng [circuit.json](circuit.json) sử dụng nút bấm ảo đã ghi nhận `61` cửa sổ hợp lệ liên tiếp cho mỗi chế độ trong `60,093 s`, `60,000 s` và `60,000 s` thiết bị. Chi tiết mẫu và dự đoán C nằm trong [circuit-windows.csv](circuit-windows.csv). Phép đo trên lưới mẫu giả lập và phép đo trên kit vật lý là hai nhóm dữ liệu độc lập.

[Ảnh mạch Wokwi khi bật LED báo lỏng chân đế](wokwi-loose.png).
