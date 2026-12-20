# Kết quả thực nghiệm mở rộng FFT trên Wokwi

Bản build mở rộng tính toán FFT 1 000 điểm đã khử DC và cả hai dải công suất phổ trục X (`20–30 Hz`, `45–55 Hz`), đồng thời vẫn cho phép chọn lại cây RMS/đỉnh cơ sở. Phép đối chiếu dữ liệu gốc dùng `60` cửa sổ 1 giây trên trình giả lập riêng QEMU ESP32: cả `120` giá trị công suất dải đều khớp NumPy với sai số tương đối cực đại `0,000067%`. Kiểm tra suy luận C độc lập trên Wokwi đạt `6 018 / 6 018`; QEMU ESP32 đạt `7 794 / 7 794` mẫu giữ riêng và điểm dò ngưỡng. Xem [kết quả đối chiếu Wokwi](../th5-fft/wokwi-parity.json) và [kết quả đối chiếu QEMU](../th5-fft/qemu-parity.json).

Tệp [runtime-observation.json](runtime-observation.json) tổng hợp `48` dòng Serial hoàn chỉnh trên ba chế độ giả lập đã hiệu chuẩn; mọi dự đoán đều khớp lớp mục tiêu. Phiên đo này chạy trên bản gửi dữ liệu thô (lần biến đổi đầu tiên bao gồm bước khởi tạo) và ghi thời gian FFT theo micro giây thiết bị mô phỏng; xem CSV dữ liệu giả lập tại [fft-runtime-observation.csv](fft-runtime-observation.csv). Bản build sự kiện có FFT dùng nhiều hơn `20 040 B` RAM tĩnh và `6 212 B` flash so với bản chỉ miền thời gian (trong đó mảng làm việc FFT chiếm `16 000 B` và hai bộ đệm mẫu luân phiên chiếm `4 000 B`).

## Kết quả trên hai phép chia cố định

| Phép chia | Luôn `normal` | Cây cơ sở | Cây tăng cường FFT |
| --- | ---: | ---: | ---: |
| Theo thời gian | `0,2820` | `0,3557` | `0,7591` |
| Ngẫu nhiên theo cụm | `0,2921` | `0,5331` | `0,7986` |

Giá trị trong bảng là Macro F1. Recall lớp lỏng chân đế theo thời gian đạt `1 080 / 1 080` (`100%`), song cây FFT vẫn phân loại nhầm `1 439` cửa sổ bình thường sang `imbalance`. Bộ dữ liệu mang tính mô phỏng nên thời gian thực và khả năng tổng quát hóa trên kit vật lý vẫn cần được đo riêng.

Phép đo định thời riêng [timed-notifications.csv](timed-notifications.csv) ghi nhận `0` thông báo bị bỏ lỡ trong suốt mỗi pha `12 s` khi tác vụ lấy mẫu 1 kHz hoạt động. Pha FFT thực hiện `12` phép biến đổi với thời gian `47,195 ms` mỗi phép (gồm phép cuối nằm ngay sau mốc 12 s) để tách riêng ảnh hưởng lịch định thời khỏi I²C. Trong bản chạy khung ảo tích hợp, trung vị thời gian FFT ấm đạt `53,117 ms`.

## Tích hợp Wokwi trực tiếp

Phiên [kiểm chứng giao diện web](../../dashboard/wokwi-fft/README.md) đã đối chiếu xuyên suốt thao tác `Apply`, phản hồi MQTT ACK, lịch sử phổ và dự đoán FFT mới hơn trong cùng lần khởi động. Tệp [event.json](event.json) ghi lại hai lần chuyển lớp dự đoán và một bản tin định kỳ 60 s trong `82,437 s` thời gian thiết bị với `4 783 B` tải trọng nhận được (đã tính `status`, `cmd`, `ack`).

Phép [so sánh lưu lượng tương đương](traffic.csv) đo được mức giảm **`34,13×`** tốc độ tải trọng (**giảm `97,07%`**). Tệp [raw.json](raw.json) ghi nhận `309` lô mẫu thô phân biệt và `163 677 B` tải trọng trong `82,663 s` thiết bị (độ phủ lô `96,56%`). Cả hai tổng đều gồm `status`, `cmd`, `ack` và chạy trên cùng sơ đồ mạch, cùng lịch lệnh. Bản gửi thô đồng thời trả đúng nhãn FFT cho cả ba chế độ hiệu chuẩn (`13` cửa sổ `normal`, `6` `imbalance`, `69` `loose` qua Serial). Bản đo từng phần trước đó cung cấp [cận dưới lưu lượng bảo thủ](raw-traffic-lower-bound.json).

Tệp [baseline-selector.json](baseline-selector.json) kiểm chứng việc chuyển về cây cơ sở qua nút bấm ảo: mô hình cơ sở xuất đúng ba chẩn đoán mong đợi trong khi hai dải công suất phổ vẫn tiếp tục được tính.
