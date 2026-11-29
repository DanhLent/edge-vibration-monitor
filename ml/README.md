# Model and FFT work

Lead: Nhat (`@GreeenyB`). Initial reference pipeline and TH5/QEMU/Wokwi summary measurements were
seeded from Danh's local handoff and reviewed, extended, and adapted on `nhat/ml-baseline`.
The public `firmware/model.c` remains the unavailable stub until the firmware PR integrates the
generated C models (`ml/generated/model.c` and `ml/generated/fft_model.c`).

## Pre-TH5 synthetic pipeline and host parity

The generator creates 12 independent synthetic groups, each containing ten non-overlapping
one-second windows for each provisional mode at 1000 Hz. The chronological split trains on groups
0–7 and tests on 8–11; the seeded random comparison holds out four complete groups with seed 339.
Both depth-at-most-three trees use float32 `[rms, peak]` (and `train_tree(..., class_weight=...)`
supports class-balance sensitivity checks).

```bash
# POSIX:
.venv/bin/python -m venv artifacts/venvs/ml
artifacts/venvs/ml/bin/python -m pip install -r ml/requirements.txt
artifacts/venvs/ml/bin/python -m unittest discover -s ml/tests -p 'test_*.py' -v
artifacts/venvs/ml/bin/python -m ml.train --output artifacts/ml/pre-th5-scaffold

# Windows (uv + MSYS2 gcc):
uv venv --python 3.12 artifacts/venvs/ml
uv pip install --python artifacts/venvs/ml/Scripts/python.exe -r ml/requirements.txt
artifacts\venvs\ml\Scripts\python.exe -m unittest discover -s ml/tests -p 'test_*.py' -v
artifacts\venvs\ml\Scripts\python.exe -m ml.train --output artifacts/ml/nhat-review
```

Host C parity compiles exported C into a temporary `.so` (POSIX) or `.dll` (Windows, with explicit
`FreeLibrary` cleanup), checks held-out rows plus node-reaching float32 boundary probes, and records
the exact dataset/probe `source` in `parity.json`. `export_tree(..., prune_identical_leaves=True)`
can collapse redundant same-class leaf splits while default `False` preserves exact 1-to-1 node
structure and SHA-256 parity with `ml/generated/`.

The cleared-output [training notebook](training.ipynb) includes TH5 feature-drift inspection,
baseline vs `class_weight="balanced"` comparison, FFT tree evaluation, C export checks, and
limitations analysis. Keep executed copies and plots under ignored `artifacts/ml/`.

Read [ML/FFT specification](../docs/ml.md) and [C/feature contract](../docs/interfaces.md) before
changing model signatures or activating firmware inference. Keep official/private data under ignored
`ml/datasets/`.

## Official TH5 reference

Run `python -m ml.th5 /path/to/TH5_HocMay.zip` from the project root in the pinned ML environment.
Outputs are written under ignored `artifacts/ml/th5`. Use the generated `model.c` (tracked at
`ml/generated/model.c`) in the integrated firmware build.

Run `python -m ml.esp32_parity prepare artifacts/ml/th5 artifacts/ml/esp32_parity --simulator`
to create a Wokwi-safe sketch with independent probes. For a private emulator, omit `--simulator`
to use official held-out rows. Compile for `esp32:esp32:esp32`, capture Serial, and run
`python -m ml.esp32_parity verify SKETCH SERIAL OUTPUT`.

## FFT comparison

Run `python -m ml.th5_fft /path/to/TH5_HocMay.zip` to reproduce both trees, their locked-split
scores, and the C exports. Copy `ml/generated/model.c` and `ml/generated/fft_model.c` into the
integrated firmware assembly. The firmware supports choosing the baseline with
`EVM_USE_FFT_MODEL=false` while still computing spectral features.

Use `python -m ml.esp32_parity prepare artifacts/ml/fft artifacts/ml/fft_probes --fft --simulator`
for a Wokwi-safe vector sketch. Omit `--simulator` for the private ESP32 emulator test of official
rows.
