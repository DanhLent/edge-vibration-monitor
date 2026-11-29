# Submission evidence

## TH5 and Wokwi results

| Evidence | Files |
| --- | --- |
| Simulated TH5 model evaluation and ESP32 parity | [RMS/peak tree](measurements/th5-model/README.md), [FFT tree](measurements/th5-fft/README.md) |
| Wokwi circuit, traffic, and runtime measurements | [RMS/peak build](measurements/wokwi-th5-traffic/README.md), [FFT build](measurements/wokwi-fft/README.md) |
| Dashboard control and telemetry | [RMS/peak capture](dashboard/wokwi-th5/README.md), [FFT capture](dashboard/wokwi-fft/README.md) |

## Provisional CLI captures

- [20261121T203825Z-0af0d6](measurements/20261121T203825Z-0af0d6/README.md) records synthetic
  telemetry and one successful mode command on the bootstrap build.
- [20261121T204925Z-606cca](measurements/20261121T204925Z-606cca/README.md) records three modes and
  ten successful commands with one-second holds. The required hold is 60 seconds per mode.

Use `measurements/` for small CSVs, `reports/` for final PDFs, and `slides/` for presentation files.
Publish large videos as GitHub release assets. See the [reporting specification](../docs/reporting.md).
