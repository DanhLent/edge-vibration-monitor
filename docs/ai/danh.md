# Danh — AI assistance

## 2026-11-21 — E2 bootstrap

AI assisted firmware sampling and protocol extraction, the unavailable-model C stub, MQTT validation,
storage, command retries, dashboard readiness, regression checks, CI, and documentation. The
networking and backend foundations came from Danh’s TH4 submission. Verification covered host C/C++,
local MQTT with a software peer, dashboard checks, and ESP32 compilation.

## 2026-11-22 — Backend and MQTT verification tooling

AI assisted the Wokwi CLI capture runner, CSV exports, and regression tests. The tooling reused TH3
capture patterns and the TH4 command correlation model. The measurements cover sampling cadence,
round-trip acknowledgment latency, and received payload bytes. The first run recorded one successful
command before the CLI connection ended. The second verified ten commands across all three modes
using one-second holds. [Capture PR](https://github.com/DanhLent/edge-vibration-monitor/pull/2) and
[provisional results](../../deliverables/README.md#provisional-cli-captures).

## 2026-11-27 — TH5 and FFT integration

AI assisted TH5 data inspection, the reference model and C export, FFT firmware, Wokwi capture tooling,
and dashboard and evidence review. Danh authored the reference work used in the matched traffic
and control measurements. [TH5 baseline](../../deliverables/measurements/th5-model/README.md) and
[FFT integration](../../deliverables/measurements/wokwi-fft/README.md).

## 2026-11-29 — Public repository cleanup

AI assisted the ownership correction, workbook roster redaction, documentation refresh, and evidence
deduplication. Verification covers the project and ML tests, dashboard checks, and ESP32 compilation.
