# Nhat — AI assistance

## 2026-11-29 — ML/FFT review, host parity, and notebook

Nhat reviewed Danh’s AI-assisted TH5 training and evaluation reference, including the depth-three
RMS/peak baseline, FFT features, C export, and locked evaluation splits. Nhat retained the original
C export hashes and extended the pipeline and notebook with AI assistance.

- Added Windows DLL compilation and cleanup, explicit parity-source metadata, and optional pruning
  of identical-class leaves in the C exporter.
- Added class weighting for sensitivity checks and tests for the export and training changes.
- Expanded the cleared training notebook with feature drift, class weighting, FFT comparison,
  and export checks.

Nhat verified 11 ML tests, synthetic host C/Python parity, and notebook formatting. The published
TH5, QEMU, and Wokwi measurements and model exports came from Danh’s reference runs.
Nhat’s replay against the official private archive is pending.
[ML contribution](https://github.com/DanhLent/edge-vibration-monitor/pull/8) and
[training notebook](../../ml/training.ipynb).
