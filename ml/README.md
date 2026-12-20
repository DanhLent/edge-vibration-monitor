# Quy trình huấn luyện mô hình và FFT

Thư mục này chứa mã nguồn huấn luyện cây quyết định độ sâu tối đa 3, xuất mã C tĩnh và kiểm tra độ trùng khớp với môi trường ESP32. Trên nhánh `main` hiện tại, hai tệp cây đã xuất nằm tại `ml/generated/{model.c,fft_model.c}`, trong khi `firmware/model.c` và `firmware/fft_model.c` vẫn là khung chờ chưa tích hợp suy luận trực tiếp trên `main`.

## Quy trình dữ liệu tổng hợp ban đầu và đối chiếu trên máy trạm

Bộ sinh dữ liệu tạo 12 nhóm độc lập, mỗi nhóm gồm 10 cửa sổ 1 giây không chồng lấn cho từng chế độ ở tần số 1 000 Hz. Phép chia theo thời gian huấn luyện trên nhóm 0–7 và kiểm tra trên nhóm 8–11; phép chia ngẫu nhiên giữ riêng 4 nhóm hoàn chỉnh với `seed = 339`. Cả hai cây dùng đầu vào `float32` gồm `[rms, peak]` (hàm `train_tree(..., class_weight=...)` hỗ trợ kiểm tra cân bằng trọng số lớp).

```bash
# Linux / macOS:
.venv/bin/python -m venv artifacts/venvs/ml
artifacts/venvs/ml/bin/python -m pip install -r ml/requirements.txt
artifacts/venvs/ml/bin/python -m unittest discover -s ml/tests -p 'test_*.py' -v
artifacts/venvs/ml/bin/python -m ml.train --output artifacts/ml/pre-th5-scaffold

# Windows (uv + MSYS2 gcc):
uv venv --python 3.12 artifacts/venvs/ml
uv pip install --python artifacts/venvs/ml/Scripts/python.exe -r ml/requirements.txt
artifacts\venvs\ml\Scripts\python.exe -m unittest discover -s ml/tests -p 'test_*.py' -v
artifacts\venvs\ml\Scripts\python.exe -m ml.train --output artifacts/ml/review
```

Kiểm tra trùng khớp trên máy trạm biên dịch mã C đã xuất sang `.so` (POSIX) hoặc `.dll` (Windows, có giải phóng bằng `FreeLibrary`), đối chiếu toàn bộ tập kiểm tra kèm các điểm dò quanh ngưỡng `float32` và ghi nguồn dữ liệu vào `parity.json`. Tùy chọn `export_tree(..., prune_identical_leaves=True)` cho phép gộp các lá cùng nhãn dư thừa; mặc định `False` giữ nguyên cấu trúc nút 1–1 và khớp SHA-256 với `ml/generated/`.

Notebook [training.ipynb](training.ipynb) (đã xóa đầu ra) trình bày phân tích trôi đặc trưng, so sánh mặc định với `class_weight="balanced"`, đánh giá cây FFT, kiểm tra xuất C và phân tích giới hạn. Các bản chạy có đầu ra và biểu đồ nên lưu trong `artifacts/ml/` (đã nằm trong `.gitignore`).

Đọc [docs/ml.md](../docs/ml.md) và [docs/interfaces.md](../docs/interfaces.md) trước khi sửa chữ ký hàm mô hình hoặc kích hoạt suy luận trên firmware. Giữ dữ liệu gốc/riêng tư trong `ml/datasets/` (đã bỏ qua bởi git).

## Đánh giá cây cơ sở trên bộ dữ liệu 60 ngày

Chạy `python -m ml.th5 /duong-dan/TH5_HocMay.zip` từ thư mục gốc dự án trong môi trường Python đã cài đặt. Kết quả được ghi vào `artifacts/ml/th5`. Cây C xuất ra được theo dõi tại `ml/generated/model.c`.

Chạy `python -m ml.esp32_parity prepare artifacts/ml/th5 artifacts/ml/esp32_parity --simulator` để tạo sketch kiểm tra độc lập chạy được trên Wokwi (bỏ `--simulator` nếu chạy trên trình giả lập riêng với mẫu kiểm tra thực tế). Biên dịch cho `esp32:esp32:esp32`, thu Serial và đối chiếu bằng:

```bash
python -m ml.esp32_parity verify SKETCH SERIAL OUTPUT
```

## So sánh với cây tăng cường FFT

Chạy `python -m ml.th5_fft /duong-dan/TH5_HocMay.zip` để tái lập cả hai cây, điểm số trên các phép chia cố định và mã C xuất ra. Trong bản firmware tích hợp, có thể chuyển về cây cơ sở bằng `EVM_USE_FFT_MODEL=false` trong khi vẫn tính các đặc trưng phổ.

Tạo sketch kiểm tra vector cho cây FFT bằng:

```bash
python -m ml.esp32_parity prepare artifacts/ml/fft artifacts/ml/fft_probes --fft --simulator
```

Bỏ `--simulator` khi kiểm tra bộ mẫu giữ riêng trên trình giả lập ESP32 cục bộ.
