# Cây quyết định cơ sở hai đặc trưng (RMS và đỉnh)

Kết quả đánh giá cây cơ sở trên bộ dữ liệu rung động máy bơm mô phỏng 60 ngày (`25 920` cửa sổ 1 giây đã trừ thành phần trung bình).

| Phép chia | Độ sâu | Macro F1 cây | Macro F1 mốc luôn `normal` |
| --- | ---: | ---: | ---: |
| Theo thời gian UTC (kiểm tra 13–30/04) | `3` | `0,3557` | `0,2820` |
| Ngẫu nhiên theo cụm (`seed = 339`) | `3` | `0,5331` | `0,2921` |

Trên tập thời gian, cây cơ sở chỉ phân loại đúng `1 / 1 080` cửa sổ lỏng chân đế (`loose`) và gán `1 079` cửa sổ còn lại sang `imbalance`. Các đầu vào tất định trên Wokwi kiểm tra đủ mọi nhánh đầu ra của hàm C. Hiệu năng chẩn đoán trên thiết bị vật lý chưa được đo.

Mã C trên máy trạm và trình giả lập riêng QEMU ESP32 đều khớp `7 776` mẫu kiểm tra kèm `21` điểm dò ngưỡng (`7 797 / 7 797`). Wokwi ESP32 khớp lưới vector độc lập kèm `21` điểm dò ngưỡng (`12 188 / 12 188`). Mã băm tệp mô hình xuất ra giống hệt nhau giữa cả hai lần chạy ESP32. Dữ liệu gốc và tệp đầu vào đối chiếu được giữ trong thư mục bỏ qua của git.
