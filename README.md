# Edge vibration monitor

CE339 N06 / E2 — Danh, Nhat, Dat

An ESP32 monitors fan and motor vibration with an MPU6050 and sends measurements over MQTT to a
FastAPI/SQLite dashboard. A depth-three decision tree uses RMS and peak acceleration. The evaluated
FFT extension adds two spectral bands.

## Verified results

| Measure | Reference | RMS/peak tree | FFT tree |
| --- | --- | ---: | ---: |
| Simulated TH5 temporal macro F1 | Always normal (0.2820) | 0.3557 | 0.7591 |
| Wokwi MQTT payload rate reduction | Matched raw-stream run | 37.79× | 34.13× |

The traffic results come from paired Wokwi runs of the integrated builds. The evaluation uses the
private simulated TH5 dataset. Physical-kit validation is pending.
See the [TH5 evaluation](deliverables/measurements/th5-fft/README.md),
[RMS/peak traffic](deliverables/measurements/wokwi-th5-traffic/README.md),
and [FFT traffic and dashboard evidence](deliverables/measurements/wokwi-fft/README.md).

The training notebook and C exports are available in [the ML directory](ml/README.md).
On `main`, `firmware/model.c` still returns `DIAGNOSIS_UNAVAILABLE`, so predictions are null and
the diagnosis LEDs stay off. Trained inference awaits Dat’s firmware PR.

## Start the backend

Use Python 3.12 for the tested development environment:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.lock
.venv/bin/python -m backend.api
```

Open [dashboard](http://127.0.0.1:8000) or [API documentation](http://127.0.0.1:8000/docs).
Runtime dependencies alone are listed in `backend/requirements.txt`. Environment overrides:
MQTT_HOST, MQTT_PORT, DB_PATH, API_PORT, COMMAND_TTL (default 15 seconds).
The default public broker is test.mosquitto.org:1883; SQLite output is ignored `artifacts/iot.db`.
Pre-v1 local databases require archival and a fresh DB_PATH.

## Wokwi and hardware

Copy `firmware/` into an ESP32 Arduino Wokwi project, keeping sketch.ino as the main sketch and using
the supplied diagram.json and libraries.txt. Wokwi Public Gateway requires an Internet broker;
backend and ESP32 both connect outward to it. There is no ESP32 web server.

Pins: MPU6050 SDA/SCL 21/22, AD0 to GND; button 18 to GND with pull-up; green/yellow/red LEDs
25/26/27 through individual 220 Ω resistors. OLED is deferred.
The checked-in sketch samples raw X-axis acceleration at a nominal 1 kHz and reports one-second
RMS, absolute peak, and crest factor. The button and dashboard select normal, imbalance, or loose
synthetic inputs. The TH5-calibrated inputs were verified in the integrated Wokwi builds.
For a physical kit, copy `config.local.h.example` to the ignored `config.local.h` and set credentials
and signal source there.
Read [hardware verification gates](docs/hardware.md) before claiming runtime behavior.

## Interfaces

Topic base: `ce339/N06/e2/esp32-01`. `/telemetry` is non-retained QoS 0; `/status` is retained
(QoS 0 online, QoS 1 Last Will); `/cmd` is non-retained QoS 1; `/ack` is non-retained QoS 0.
Commands use IDs, expiry, duplicate-result caching, and one-second application retries. Dashboard
controls require a connected/subscribed backend and a fresh online synthetic device with ready clock
and sampling. Current mode comes from live status; historical window mode remains attached to its features.
The unavailable C stub and all JSON/REST definitions are in [interface contract](docs/interfaces.md).

## Verification and documentation

The repository checks cover the backend, local MQTT transport, host-compiled firmware, dashboard,
and ESP32 compilation. The ML suite separately checks the training pipeline and host C export parity.
See the [verification commands](docs/workflow.md#reproduce-checks) and [ML setup](ml/README.md).

See the [specifications](docs/README.md), [project status](STATE.md), and
[submission evidence](deliverables/README.md). The [course requirements](docs/requirements.md)
preserve the relevant technical scope and workbook hash.

## TH4 provenance and AI use

The backend, dashboard, and Arduino networking reuse foundations from Danh’s TH4 submission.
AI assisted the E2 firmware scaffold, MQTT/API contracts, backend and dashboard, ML/FFT work,
measurement tooling, tests, CI, and documentation. See the [AI log](docs/ai-log.md) for member
contributions and verification details.

## Capture integration measurements

The Wokwi capture runner records MQTT cadence, acknowledged mode commands, command latency,
and received payload bytes. Follow the [capture and review instructions](docs/reporting.md#wokwi-cli-capture).
