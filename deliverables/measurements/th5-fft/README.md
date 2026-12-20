# Đánh giá cây quyết định tăng cường FFT

Cả hai bộ phân loại scikit-learn đều dùng độ sâu tối đa 3, `seed = 339`, cùng `18 144` mẫu huấn luyện và `7 776` mẫu kiểm tra trên mỗi phép chia. Tập kiểm tra theo thời gian bắt đầu từ ngày 13/04 UTC; tập ngẫu nhiên theo cụm giữ nguyên từng cụm gốc 3 cửa sổ và không chồng lấn. Hai đặc trưng bổ sung duy nhất là công suất phổ trục X ở dải `20–30 Hz` và `45–55 Hz` (đơn vị `g²`). Mã C của cây cơ sở đã lưu trữ được tái lập trùng khớp từng byte.

| Phép chia | Luôn `normal` | Cây RMS/đỉnh | Cây RMS, đỉnh và dải phổ |
| --- | ---: | ---: | ---: |
| Theo thời gian | `0,2820` | `0,3557` | `0,7591` |
| Ngẫu nhiên theo cụm | `0,2921` | `0,5331` | `0,7986` |

Toàn bộ giá trị trong bảng là Macro F1. Trên tập thời gian, F1 từng lớp của cây FFT đạt `0,8360` (`normal`), `0,4623` (`imbalance`) và `0,9791` (`loose`). Mô hình FFT nhận diện đúng `1 080 / 1 080` cửa sổ lỏng chân đế (`loose`), nhưng vẫn phân loại nhầm `1 439 / 5 700` cửa sổ bình thường sang `imbalance` và `6` cửa sổ sang `loose`. Trên tập ngẫu nhiên theo cụm, recall lớp `imbalance` chỉ đạt `238 / 780`. Bộ dữ liệu mô phỏng một kịch bản máy bơm duy nhất nên khả năng tổng quát hóa trên phần cứng thực chưa được đo.

Tệp [evaluation.json](evaluation.json) lưu ma trận nhầm lẫn, F1 từng lớp, số lượng mẫu, mã băm và thống kê đối chiếu trên máy trạm. Toàn bộ `7 794` vector trên mỗi phép chia đều khớp trong mã C trên máy trạm (gồm cả điểm dò sát hai phía của mỗi ngưỡng học được). Trình giả lập riêng QEMU ESP32 khớp `7 794 / 7 794` vector thời gian và ngưỡng; Wokwi ESP32 khớp `6 018 / 6 018` vector độc lập và ngưỡng. Xem [kết quả đối chiếu QEMU](qemu-parity.json) và [kết quả đối chiếu Wokwi](wokwi-parity.json).
