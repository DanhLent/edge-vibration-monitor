# Project status — CE339 N06 / E2

Updated 2026-11-29.

- Danh (@DanhLent) leads backend and MQTT, Nhat (@GreeenyB) leads ML and FFT, and Dat
  (@nguyenngac214) leads firmware and Wokwi.
- Nhat’s training pipeline, cleared notebook, and generated C models are on `main`.
  Trained inference in `firmware/model.c` awaits Dat’s firmware PR.
- Integrated Wokwi builds verified the three calibrated modes, acknowledged dashboard control,
  and class-change publishing with a 60-second heartbeat.
  [RMS/peak evidence](deliverables/measurements/wokwi-th5-traffic/README.md) and
  [FFT evidence](deliverables/measurements/wokwi-fft/README.md).
- The simulated TH5 evaluation includes temporal and grouped-random splits, confusion matrices,
  an always-normal reference, and ESP32/Python parity summaries.
  [Baseline evaluation](deliverables/measurements/th5-model/README.md) and
  [FFT evaluation](deliverables/measurements/th5-fft/README.md).
- The final report draft passed review of its figures, tables, and MQTT examples. The submission
  revision, verified public Wokwi link, final media, and physical-kit measurements are pending.
- Local verification passed 27 project tests and 11 ML tests. The dashboard checks and ESP32
  compilation also passed.
