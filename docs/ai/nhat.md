# Nhật ký AI – Trần Minh Nhật

## 29/11/2026 – Huấn luyện và kiểm chứng mô hình

Rà soát quy trình huấn luyện tham chiếu của Danh, gồm cây RMS/đỉnh độ sâu 3, đặc trưng FFT, xuất mã C và các tập dữ liệu đánh giá cố định. AI hỗ trợ mở rộng quy trình và notebook:

- Bổ sung biên dịch DLL trên Windows, dọn tệp tạm và thông tin nguồn của phép đối chiếu dự đoán.
- Bổ sung tùy chọn cắt gọn các lá cùng lớp trong quá trình xuất mã C và trọng số lớp để khảo sát độ nhạy.
- Mở rộng kiểm thử và notebook với phân tích biến động đặc trưng, so sánh FFT và kiểm tra mã xuất.

Đã kiểm chứng 11 bài test học máy, đối chiếu C/Python trên dữ liệu tổng hợp và định dạng notebook. Mã C xuất ban đầu được giữ nguyên mã băm.

Tại thời điểm ghi nhật ký, số liệu đánh giá trên bộ dữ liệu gốc, QEMU và Wokwi cùng các mô hình công bố vẫn lấy từ lượt chạy tham chiếu của Danh. Việc chạy lại trên bộ dữ liệu gốc chưa được thực hiện bởi Nhật.

Tài liệu: [notebook huấn luyện](../../ml/training.ipynb), [đóng góp vào quy trình học máy](https://github.com/DanhLent/edge-vibration-monitor/pull/8).
