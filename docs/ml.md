# Quy trình mô hình ML và mở rộng FFT

Phụ trách: Nhật. Quy chuẩn giao diện suy luận C xem tại [đặc tả giao diện](interfaces.md).

## Tổng quan mô hình và tập dữ liệu

Hệ thống đánh giá song song hai mô hình cây quyết định `scikit-learn` có độ sâu tối đa `3` (`seed = 339`) trên bộ dữ liệu rung động máy quay mô phỏng 60 ngày (`25 920` cửa sổ 1 giây, lấy mẫu 1 kHz, đã khử thành phần DC):

1. **Cây cơ sở (bắt buộc):** chỉ dùng 2 đặc trưng miền thời gian kiểu `float32` là `rms` và `peak` (`ml/generated/model.c`).
2. **Cây tăng cường FFT (nâng cao):** dùng 4 đặc trưng `float32` gồm `rms`, `peak`, công suất dải `20–30 Hz` (`p1x`) và `45–55 Hz` (`p2x`) trích xuất từ FFT 1 000 điểm (`ml/generated/fft_model.c`).

Dữ liệu thô gốc được giữ cục bộ ngoài Git trong thư mục `ml/datasets/`. Kho mã nguồn chỉ theo dõi mã huấn luyện, notebook [ml/training.ipynb](../ml/training.ipynb) (đã xóa đầu ra), hai tệp C xuất ra tại `ml/generated/` và các bảng kết quả tổng hợp tại `deliverables/measurements/`.

## Chia tập đánh giá và chỉ tiêu chất lượng

Cả hai mô hình đều được đánh giá trên cùng hai phép chia 70/30 (`18 144` mẫu huấn luyện, `7 776` mẫu kiểm tra) và đối chiếu trực tiếp với bộ phân loại tham chiếu luôn dự đoán `normal`:

- **Chia theo thời gian (UTC):** dùng mốc cắt `2026-04-13T00:00:00Z` (tập kiểm tra từ 13/04 đến 30/04) để phản ánh khả năng chịu trôi mức rung nền theo thời gian.
- **Chia ngẫu nhiên theo cụm:** chia nguyên khối các cụm 3 cửa sổ không chồng lấn (`8 640` cụm, `seed = 339`) để tránh rò rỉ dữ liệu giữa tập huấn luyện và tập kiểm tra.

Các chỉ số báo cáo gồm ma trận nhầm lẫn theo thứ tự `normal / imbalance / loose`, F1 từng lớp và **Macro F1** (`zero_division=0`). Tóm tắt kết quả chi tiết nằm tại [th5-model](../deliverables/measurements/th5-model/README.md) và [th5-fft](../deliverables/measurements/th5-fft/README.md).

## Xuất mã C và kiểm chứng trùng khớp 100%

- Thứ tự tham số và ép kiểu `float32` giữ đồng nhất tuyệt đối với `scikit-learn`.
- Ngưỡng chia nút xuất đủ 17 chữ số thập phân có nghĩa (`double`) và bảo toàn nhánh `<=` cùng ánh xạ tường minh từ `tree.classes_` sang mã lớp C (`0`, `1`, `2`).
- Bộ đối chiếu `ml/export_tree.py` hỗ trợ kiểm tra trực tiếp trên máy trạm (`.so` trên POSIX, `.dll` trên Windows kèm giải phóng bằng `FreeLibrary`), kiểm tra toàn bộ tập kiểm tra cùng các điểm dò `float32` sát hai phía của mọi ngưỡng nút chia. Tùy chọn `prune_identical_leaves=True` cho phép gộp lá trùng nhãn; mặc định `False` bảo toàn cấu trúc nút 1–1 khớp SHA-256 với `ml/generated/`.
- Đối chiếu trên ESP32 thật/mô phỏng (`ml/esp32_parity.py`) đã đạt tỷ lệ khớp **100%** giữa C và Python trên các bộ vector kiểm thử ở cả QEMU ESP32 (`7 797 / 7 797` cho cây cơ sở, `7 794 / 7 794` cho cây FFT) và Wokwi (`12 188 / 12 188` và `6 018 / 6 018`).

## Môi trường và lệnh tái lập

Môi trường Python 3.12 cho phần ML được tách riêng trong thư mục bỏ qua `artifacts/venvs/ml` (để bộ kiểm thử backend/firmware chính không phụ thuộc thư viện ML). Bộ kiểm thử `ml/tests/` kiểm tra tính tái lập, không rò rỉ cụm, điểm biên `float32` và đối chiếu C/Python trên dữ liệu tổng hợp cục bộ (12 nhóm × 10 cửa sổ/chế độ, `seed = 339`) mà không cần tệp dữ liệu gốc.

```bash
# Linux / macOS:
python3 -m venv artifacts/venvs/ml
artifacts/venvs/ml/bin/python -m pip install -r ml/requirements.txt
artifacts/venvs/ml/bin/python -m unittest discover -s ml/tests -p 'test_*.py' -v
artifacts/venvs/ml/bin/python -m ml.train --output artifacts/ml/scaffold-check

# Windows (PowerShell + uv + MSYS2 gcc):
uv venv --python 3.12 artifacts/venvs/ml
uv pip install --python artifacts/venvs/ml/Scripts/python.exe -r ml/requirements.txt
artifacts\venvs\ml\Scripts\python.exe -m unittest discover -s ml/tests -p 'test_*.py' -v
artifacts\venvs\ml\Scripts\python.exe -m ml.train --output artifacts/ml/scaffold-check
```

Lệnh tái lập trên bộ dữ liệu 60 ngày và sinh sketch đối chiếu ESP32 xem thêm tại [ml/README.md](../ml/README.md).
