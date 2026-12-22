# Dat — AI assistance

## 2026-12-20 — Firmware acquisition, FFT, fixes, and host verification

Adapted Danh’s AI-assisted firmware/FFT reference handoff (`artifacts/handoff/dat/advanced/reference.patch`,
excluding the duplicate parity JSON already consolidated at `deliverables/measurements/wokwi-fft/raw-feature-parity.json`)
with AI assistance in Antigravity on branch `dat/firmware-wokwi`.

- Kept `firmware/model.c` and `firmware/fft_model.c` as unavailable stubs on `main` (and kept `firmware/diagram.json` unchanged to match `test_wiring_matches_firmware`).
- Passed exact MPU6050 `int16_t rawX` counts from `readAcceleration()` into physical FFT frames to avoid float-rescaling overflow at `+4.0 g`.
- Shared `applyBaselinePrediction()` across synthetic and physical paths so physical windows fall back to the mandatory RMS/peak tree when `EVM_USE_FFT_MODEL=false`, the FFT model is unavailable, or a frame is rejected.
- Logged failed batch index in `publishRaw()` when `mqtt.publish` returns false.
- Added host unit test coverage for the `fft_model.c` stub and schema v2 telemetry serialization (`test_fft_stub_and_schema_v2_serialization`).
- Verified locally with Windows Python 3.12, WinLibs `g++`/`gcc` 16.2.0, Node.js 22.24.0, and Arduino CLI 1.6.0 (`esp32:esp32@4.0.0`, `PubSubClient@2.8.0`, `ArduinoJson@7.4.3`).

The published Wokwi/QEMU measurements on `main` remain from Danh’s reference runs. Complete public
Wokwi web verification, 60-second-per-mode acceptance on the updated firmware, and physical-kit
validation remain pending.
