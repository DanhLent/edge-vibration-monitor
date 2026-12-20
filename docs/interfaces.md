# Đặc tả giao diện và giao thức (Đề tài E2)

Phụ trách: Danh (backend/MQTT), Đạt (firmware), Nhật (mô hình). Ví dụ bản tin chuẩn nằm tại `tests/fixtures/interfaces.json`.

## Kênh MQTT và vận chuyển

Tiền tố kênh: `ce339/N06/e2/esp32-01`. Dịch vụ backend đăng ký bằng ký tự đại diện `+` chỉ ở phân đoạn mã thiết bị.

| Hậu tố | Chiều truyền | QoS | Retain |
| --- | --- | --- | --- |
| `/telemetry` | ESP32 → backend | 0 | Không |
| `/status` | ESP32 → backend | 0; LWT QoS 1 | Có |
| `/cmd` | Backend → ESP32 | 1 | Không |
| `/ack` | ESP32 → backend | 0 | Không |

Wokwi Public Gateway yêu cầu broker MQTT truy cập được từ Internet (mặc định `test.mosquitto.org:1883`). `PubSubClient` gửi ở QoS 0 nên việc thất lạc gói ACK được phục hồi bằng cơ chế gửi lại ở tầng ứng dụng. Bản tin `/telemetry` và `/ack` có cờ `retain` đều bị từ chối. Bản tin `/status` rỗng chỉ dùng để xóa cờ retain trên broker và bị bỏ qua khi nạp dữ liệu.

## Bản tin đo lường (`/telemetry`)

Phiên bản lược đồ `schema_version = 1` gồm các trường miền thời gian dưới đây; phiên bản `schema_version = 2` bổ sung các trường phổ FFT. Cả hai phiên bản đều từ chối trường lạ. `status`, `cmd` và `ack` luôn dùng `schema_version = 1`. `boot_id` là chuỗi 8 ký tự hex thường sinh ngẫu nhiên khi khởi động; `window_id` tăng dần trong cùng phiên khởi động.

| Trường | Định nghĩa |
| --- | --- |
| `schema_version`, `boot_id`, `window_id` | Phiên bản lược đồ và định danh cửa sổ đo |
| `ts` | Giây Unix tại thời điểm đóng cửa sổ (`null` nếu đồng hồ thiết bị chưa đồng bộ NTP) |
| `uptime_ms` | Thời gian chạy của thiết bị tính bằng ms (`uint32`, quay vòng sau khoảng 49,7 ngày) |
| `window_duration_us` | Độ dài thực tế của cửa sổ tính bằng µs (tối thiểu `1,000,000` µs) |
| `rms`, `peak`, `crest_factor` | Giá trị không âm hữu hạn: RMS, đỉnh tuyệt đối và tỷ số `peak/rms` (bằng `0` khi tín hiệu bằng `0`) |
| `fs_hz`, `sample_count`, `actual_hz` | Tần số danh định, số mẫu thu được (> 0) và tần số thực đo `sample_count × 1,000,000 / window_duration_us` |
| `missed_samples` | Tổng cộng dồn thông báo timer bị bỏ lỡ từ lúc khởi động (không phải số lỗi I2C) |
| `source`, `mode` | `synthetic` đi kèm `normal`/`imbalance`/`loose`; `mpu6050` có `mode = null` |
| `sensor_ok` | Toàn bộ lần đọc MPU6050 trong cửa sổ đều thành công; cửa sổ vật lý bị lỗi sẽ bị hủy |
| `model_ready`, `prediction` | `false`/`null` khi chưa có suy luận hợp lệ; khi `true` phải thuộc một trong ba nhãn hợp lệ |

Firmware hỗ trợ FFT gửi `schema_version = 2` với trường `spectrum` gồm `p1x`, `p2x` (đơn vị `g²`) và `fft_us` (số nguyên thời gian biến đổi tính bằng µs), hoặc `null` nếu không đủ điều kiện tính phổ. Dải phổ hợp lệ đòi hỏi đúng `1 000` mẫu ở `1 kHz` với độ dài cửa sổ trong khoảng `1,000,000–1,002,000` µs. Công suất hai dải tần là tổng phổ một phía `2|X[k]|²/N²` trên chuỗi gia tốc trục X đã khử DC cho các bin `20–30` và `45–55` (tính cả biên). `model_variant` nhận `fft` khi dùng cây FFT, `baseline` khi dùng cây RMS/đỉnh, và `null` khi chưa sẵn sàng.

Đặc trưng miền thời gian được tính trực tuyến bằng thuật toán Welford đã khử DC trong `firmware/features.cpp`:
`rms = sqrt(sum((x - mean)²)/N)`, `peak = max(max(x) - mean, mean - min(x))`, `crest_factor = peak / rms` (bằng `0` khi `rms = 0`).
Đơn vị gia tốc là **`g`**, quy đổi từ số nguyên có dấu `int16` trục X ở thang đo **`±4 g` (`8,192` LSB/g, `rawX / 8192.0f`)**.
Tín hiệu giả lập dùng sóng 25 Hz / 50 Hz lượng tử hóa kèm xung thưa phù hợp thang biên độ huấn luyện. Kiểm tra nhất quán `crest_factor` và `actual_hz` dùng sai số tương đối `1e-4`, sai số tuyệt đối `1e-6`; bất đẳng thức `peak >= rms` cho phép sai số làm tròn `1e-6`.

Cửa sổ đóng trước khi nạp mẫu ranh giới; đổi chế độ sẽ hủy cửa sổ cũ đang dở dang. Khi trễ timer, thiết bị chỉ thực hiện một lượt đọc thực tế và tăng bộ đếm `missed_samples`, tuyệt đối không nội suy mẫu thiếu. Firmware chỉ giữ cửa sổ hoàn chỉnh mới nhất; SQLite lưu mỗi bộ `(device, boot_id, window_id)` đúng một lần. Biểu đồ lịch sử dùng thời gian nhận trên máy chủ; trạng thái trực tuyến mới của một `boot_id` khác sẽ chuyển định danh phiên hiện tại trong khi dữ liệu `boot_id` cũ vẫn được giữ trong lịch sử.

## Trạng thái và hiện diện (`/status`)

Bản tin trực tuyến yêu cầu đủ: `schema_version`, `boot_id`, `connection="online"`, `source`, `mode`, `sensor_ok`, `clock_ready`, `sampling_ok` và `model_ready`. Lỗi cấu hình MPU6050 giữ nguyên trạng thái lỗi cho tới khi khởi động lại. `sampling_ok` xác nhận tác vụ và timer lấy mẫu khởi tạo thành công.

Bản tin LWT (Last Will and Testament) chỉ gồm `schema_version`, `boot_id` và `connection="offline"`. LWT của `boot_id` cũ không thể đánh dấu phiên hiện tại thành `offline`. Bản tin `/status` trực tuyến được gửi khi kết nối, khi thay đổi chế độ/sức khỏe/đồng hồ và định kỳ mỗi **5 giây** (`STATUS_HEARTBEAT_MS = 5000`). Trạng thái hiện diện chuyển sang `stale` sau 45 giây không nhận được `/status` mới hoặc cửa sổ `/telemetry` duy nhất mới. Bản tin retain cũ từ broker không được xem là tín hiệu sống mới sau khi backend khởi động lại.

Các trạng thái kết nối trả qua REST API: `online`, `offline`, `unknown` (chưa quan sát bản tin trực tiếp trong phiên kết nối hiện tại) và `stale` (quá hạn 45 giây). Bản tin `/telemetry` không ghi đè chế độ hiện hành hay trạng thái sức khỏe do `/status` quản lý.

## Lệnh điều khiển (`/cmd`) và xác nhận (`/ack`)

```json
{"schema_version":1,"id":"cfixture","action":"set_mode","mode":"loose","exp":1795300000}
```

Mã lệnh `id` dài 1–15 ký tự ASCII (`[A-Za-z0-9_-]`), hạn `exp` là giây Unix kiểu `uint32`. Chỉ nguồn `synthetic` mới chấp nhận lệnh `set_mode`; lần thực thi đầu tiên yêu cầu đồng hồ đã đồng bộ NTP và `now < exp`. REST API chỉ cho phép tối đa một lệnh đang chờ (`pending`) trên mỗi thiết bị với **TTL mặc định 15 giây**.

Dịch vụ ghi lệnh vào SQLite trước khi phát MQTT, gửi lại mỗi giây với cùng `id`, `mode`, `action` và `exp` trong thời gian chờ trước khi hết hạn, và khôi phục lệnh chưa hết hạn nếu dịch vụ khởi động lại.

Bản tin `/ack` gồm: `schema_version`, `boot_id`, `id`, `result`, `mode`. Giá trị `result` thuộc `{done, bad, expired, clock, unsupported}`; chỉ `done` trả kèm tên chế độ đã áp dụng, các kết quả còn lại trả `mode = null`. Backend đối chiếu đúng thiết bị, `boot_id` hiện tại, `id` lệnh, chế độ khớp yêu cầu và kiểm tra quá hạn theo `received_at >= exp`. Firmware lưu 8 kết quả lệnh gần nhất trong RAM để phát lại kết quả cũ khi nhận trùng `id` mà không thực thi lại. Kết quả `done` xác nhận đã đổi chế độ tín hiệu đầu vào; cửa sổ đặc trưng của chế độ mới sẽ tới sau một chu kỳ 1 giây hoàn chỉnh.

## Giao diện REST (`/api/v1`)

- `GET /api/v1/devices`: danh sách thiết bị, trạng thái kết nối, cờ sẵn sàng và cửa sổ mới nhất của `boot_id` hiện tại.
- `GET /api/v1/devices/{id}/latest`: cửa sổ mới nhất của thiết bị (trả `404` nếu chưa có).
- `GET /api/v1/devices/{id}/telemetry?from=&to=&field=`: chuỗi thời gian theo giờ nhận máy chủ (`from`/`to` dạng giây Unix hoặc ISO có múi giờ) cho các trường `rms`, `peak`, `crest_factor`, `p1x`, `p2x` (bỏ qua cửa sổ có `spectrum = null` khi truy vấn phổ).
- `POST /api/v1/devices/{id}/commands`: nhận `{"action":"set_mode","mode":"loose"}`; trả `202` kèm `command_id`, trạng thái và hạn `exp`. Lỗi: `404` (sai thiết bị), `409` (thiết bị chưa sẵn sàng hoặc đang có lệnh chờ), `422` (dữ liệu sai), `503` (mất kết nối MQTT).
- `GET /api/v1/commands` và `GET /api/v1/commands/{id}`: danh sách và chi tiết vòng đời lệnh (tự cập nhật quá hạn khi truy vấn).
- `GET /api/v1/stats`: thống kê tổng cửa sổ đã lưu, số bản tin/byte payload nhận được, số bản tin bị từ chối, trạng thái broker và nhật ký gần nhất.

Độ trễ điều khiển thành công tính bằng `updated - created` khi ACK là `done` (các lệnh lỗi/hết hạn không tính vào thống kê độ trễ thành công).

## Chữ ký hàm suy luận C

Tệp `firmware/model.h` và `firmware/fft_model.h` khai báo các hàm liên kết `extern "C"`:

```c
bool model_is_ready(void);
int8_t model_predict(float rms, float peak);

bool fft_model_is_ready(void);
int8_t fft_model_predict(float rms, float peak, float p1x, float p2x);
```

Thứ tự đầu vào kiểu `float32` lần lượt là `rms`, `peak` (và `p1x`, `p2x` cho cây FFT); `crest_factor` không đưa vào cây. Mã lớp đầu ra: `-1` (chưa sẵn sàng), `0` (`normal` — LED xanh), `1` (`imbalance` — LED vàng), `2` (`loose` — LED đỏ). Trên nhánh `main`, `firmware/model.c` và `firmware/fft_model.c` là khung chờ trả `false`/`-1`; hai cây đã huấn luyện và kiểm chứng đối chiếu 100% nằm tại `ml/generated/{model.c,fft_model.c}` (xem [đặc tả mô hình](ml.md)).
