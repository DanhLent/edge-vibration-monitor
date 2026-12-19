# Hardware, acquisition, and Wokwi

Lead: Dat. Shared feature definitions and JSON behavior live in [interfaces](interfaces.md).

| Component | Connection |
| --- | --- |
| MPU6050 | SDA 21, SCL 22, 3.3 V, GND, AD0 to GND; address 0x68 |
| Mode button | GPIO 18 to GND; INPUT_PULLUP, 30 ms debounce |
| Normal / imbalance / loose LEDs | GPIO 25 / 26 / 27 through individual 220 Ω resistors to anodes; cathodes to GND |

Use one ESP32 DevKit C v4 and the supplied diagram. OLED is deferred.
The MPU6050 is configured for ±4 g and 8,192 counts/g, 1 kHz output, a 184 Hz
accelerometer filter, and 400 kHz I²C. Physical acquisition uses a dedicated timer
and sampling task. A failed physical read discards the partial window.

Wokwi builds each one-second synthetic window at 1,000 uniformly spaced virtual
sample positions. It probes the static MPU6050 once per window for health and
keeps physical I²C out of the synthetic sampling loop. This follows the TH5
starter's simulated sampling convention. The generated rate describes the
virtual signal grid. Device uptime in Serial identifies actual processing cadence.

The three deterministic profiles use quantized 25 Hz waves with sparse
transients. Their centered RMS/peak pairs in g are approximately 0.0946/0.2534,
0.1644/0.3514, and 0.1336/0.3263 for normal, imbalance, and loose mounting.
Changing mode discards the partial old window. A debounced button and MQTT
commands change the input mode. Diagnosis LEDs follow the generated tree result.

The default build publishes an initial feature window, prediction changes, and a
60-device-second feature heartbeat. Status publishes independently, including a
five-device-second presence interval. A 20-second MQTT keepalive and frequent
status updates accommodate the difference between Wokwi and broker wall clocks.
SNTP starts after association and has three server choices. After reconnect the newest
complete snapshot is sent. QoS 0 allows loss and the next heartbeat refreshes it.
A local scratch config can set `EVM_PUBLISH_MODE` to 1 for periodic feature
measurements or 2 for the synthetic raw baseline. The raw baseline publishes four
250-sample little-endian int16 batches per second. Each starts with an 8-byte boot
ID, 4-byte window ID, 4-byte uptime, and one-byte batch index.

## Wokwi verification gate

Copy `firmware/` into an ESP32 Arduino Wokwi project with sketch.ino as the main sketch, the supplied
diagram.json and libraries.txt. Run at least 60 seconds in each input mode; record actual rates,
window durations/counts, missed timer notifications, sensor health, and MQTT behavior in CSV.
Exercise button bounce, dashboard commands, clock synchronization, and broker reconnects. Validate
captured device JSON with the backend codec and check current mode does not revert on an old window.
State whether readings are synthetic or physical. A compiled sketch and host tests are not runtime evidence.

## Physical-kit gate

Copy `config.local.h.example` to ignored `config.local.h`, set credentials and EVM_USE_SYNTHETIC=false,
and rebuild. Confirm official TH5 axis/units/preprocessing first. Verify IMU initialization, rate,
mounting/orientation, zero-motion/DC behavior, disconnection faults, and physical signal limits.
Capture hardware evidence and classify limitations before claiming physical diagnosis accuracy.
Keep raw uniformly sampled signals and timing evidence for FFT evaluation; frames with sampling
gaps require an explicit handling policy and cannot silently be treated as uniformly sampled data.

## Acquisition and tuning notes

The initial tuning and FFT implementation was adapted from Danh’s AI-assisted reference handoff.
X-axis acquisition requests only its two bytes. The 30 ms press-only debounce helper is shared with
host tests. Sampling readiness remains false unless task creation, timer creation, and start succeed.

The earlier 331 missed notifications include 303 in the first window and only 28 later. Starting
sampling after synchronous network initialization addresses a plausible startup cause; a before/after
device measurement is required before claiming that cause proven. Startup losses and contiguous-window
steady losses must be reported separately, alongside device-time/wall-time throughput.

Candidate settings are 1000 Hz / 184 Hz bandwidth (divider 0), 500 / 94 (divider 1), 250 / 94
(divider 3), and 200 / 44 (divider 4). Each bandwidth is below its Nyquist frequency, but the filter
is not a brick-wall antialias filter. The 3 ms impulses are not band-limited and become under-resolved
at lower rates; 44 Hz bandwidth attenuates the physical 50 Hz harmonic. Synthetic waves bypass the
IMU filter and retain provisional amplitudes. Official TH5 calibration and physical verification remain required.

Use two device seconds per mode and ten commands for bounded candidate diagnostics; shortened runs
do not pass the 60-second gate. Commit candidate firmware before capture, use sibling local trial
commits, and adopt only a measured selected configuration into the draft history. Do not spend quota
on a rate sweep if the service produces no boot output; retain 1000 Hz until comparative data exists.

### Bounded continuation — 2026-11-24
The unchanged-main two-second diagnostic produced 21 comparison windows and ten successful automatic commands. Contiguous same-mode steady windows measured 998.1027–1000.007 Hz with nine missed ticks (0.08180%); the first window reported 301 startup missed ticks. Device/receiver span ratio was 0.16547 device seconds per wall second. This baseline is synthetic; startup and transition loss are reported separately.

Four sibling local settings trials were prepared. The 1000/184 Hz trial compiled but stopped before boot Serial and yielded no sampling data. Stop-on-zero-boot prevented 500/94, 250/94, 200/44 and the 60-second attempt. All temporary refs were deleted, no trial was adopted, and the original 1000 Hz configuration remains.

Once simulator boot is reliable, select the highest candidate that completes all three modes and ten commands, keeps each steady measured rate within 5% of nominal, and drops at most 1% of steady ticks. Require contiguous same-mode windows in every mode; exclude and report startup/transition losses. Short-run qualification does not replace the 60-device-second-per-mode or physical/TH5 calibration gates.

## FFT extension

The 1,000-point mixed-radix FFT uses a centered, rectangular one-second
X-axis frame at 1 kHz. It sums inclusive 1 Hz bins 20–30 and 45–55 with
single-sided scaling 2/N². Wokwi uses the virtual 1 kHz grid. Physical
acquisition hands off a preallocated buffer only for 1,000 samples,
a 1.000–1.002 s duration, no new missed notifications, and no gap over 1.5 ms.
The loop computes the FFT using the other buffer. An invalid frame
falls back to the mandatory RMS/peak tree and reports null spectrum.

Set `EVM_USE_FFT_MODEL=false` to keep spectral telemetry with baseline
inference. Set `EVM_ENABLE_FFT=false` for the v1 time-domain path.
Copy Nhat's two generated C files into the private assembled sketch for
trained inference.

`firmware/model.c` and `firmware/fft_model.c` remain unavailable stubs on `main`; copy Nhat’s two
generated C files into a private assembled sketch for trained inference. On the physical path,
`acquireSamples()` preserves exact `int16_t` `rawX` counts for FFT frames (avoiding float-rescaling
overflow at +4 g) and evaluates the mandatory RMS/peak baseline via `applyBaselinePrediction()`
before optional FFT handoff, so rejected frames or `EVM_USE_FFT_MODEL=false` keep baseline
predictions when the baseline model is linked. Incomplete raw batch publishes log the failed batch
index on Serial.

`tests/fft/replay.py` verifies the private raw trace against NumPy; the consolidated QEMU summary is
at [raw-feature-parity.json](../deliverables/measurements/wokwi-fft/raw-feature-parity.json).
`tests/fft/timer_benchmark.ino` compares a 1 kHz timer under Wokwi load.
The virtual-sample run and timer benchmark exercise separate paths.
Physical MPU6050 acquisition timing awaits hardware.
