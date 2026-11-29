# ML and FFT gates

Lead: Nhat. The baseline and FFT evaluation pipelines in `ml/` follow the official simulated TH5
dataset contract with the locked April 13 UTC cutoff (`2026-04-13T00:00:00Z`). Exported C models
and aggregate parity/metric summaries are tracked under `ml/generated/` and
`deliverables/measurements/` (initially populated from Danh's local TH5 reference run; local replay
by Nhat against `TH5_HocMay.zip` remains a verification step).
The mandatory baseline remains a scikit-learn decision tree of depth ≤3 using only RMS and absolute peak.
Read [C/feature contract](interfaces.md) before training or exporting.

## Data acceptance

Store original and derived data under ignored `ml/datasets/`. Track only safe metadata: source and
SHA-256, RMS/peak columns, units, axis, gravity/DC preprocessing, class mapping, time/order information,
and original sampling rate. Inspect ranges and calibrate Dat's synthetic amplitudes and feature
calculation to match the official data before evaluating simulation predictions. Preserve raw data.
Missing reliable acquisition order blocks a temporal-split claim; document it and obtain clarification.

Keep an untouched temporal test partition and record the split boundaries, acquisition grouping,
leakage controls, and random seed in the notebook. Define the exact split after dataset inspection;
do not fabricate chronology or mix overlapping acquisition windows across train/test.
Compare temporal and random splits, confusion matrices in normal/imbalance/loose order, and F1 with
an explicit averaging convention. Macro F1 is the default reporting convention. Evaluate an
always-normal classifier on each corresponding test partition.

## Export and activation

Keep RMS/absolute-peak input order and float32 coercion consistent with sklearn inference. Export
actual learned thresholds with sufficient precision (17 significant decimal digits), preserve <=
branch routing, and map tree.classes_ explicitly to the C class IDs. Do not round thresholds for display
and then reuse the display values in C.

Replace only the generated model implementation and coordinated interface changes. Keep readiness
false for deployment until actual ESP32/Python test vectors agree 100%, including held-out vectors
and float32 values at/immediately adjacent to every threshold. Record vectors, predictions, model/data
hashes, export settings, and device evidence in the parity table. Host C comparisons supplement
this gate; untrained stub tests do not count as trained-model accuracy or ESP32 parity.

## Advanced FFT

Retain the mandatory two-feature tree and evaluate FFT separately. Frequency features require
available raw signals and trustworthy timing; an RMS/peak-only table is insufficient for FFT.
Select FFT size, sampling/window treatment, features, and evaluation after inspecting raw data.
Compare against the mandatory baseline using compatible evaluation partitions and report MCU
resource/timing cost plus limitations. Int8 MLP is optional and is not selected bootstrap work.
Commit the training notebook with outputs cleared of private records, reproducible export code,
safe evaluation summaries, and model/parity artifacts. Each member must understand their own code.

## Local scaffold and cross-platform host parity

The pre-TH5 synthetic generator and unit tests verify reproducibility, leakage-free group splits,
float32 threshold boundary probing, and host C/Python parity without requiring private TH5 data.
`ml/export_tree.py` supports both POSIX (`.so` with `-fPIC`) and Windows (`.dll` with explicit
`FreeLibrary` handle release) host parity checks, records explicit `source` metadata in
`parity.json`, and offers optional `prune_identical_leaves=True` while preserving byte-identical
default exports for ESP32 parity.

`ml/requirements.txt` pins the separate Python 3.12 ML environment under ignored `artifacts/venvs/ml`.
ML tests live under `ml/tests/` and run explicitly with that interpreter; the main baseline environment
and `tests/` do not import ML packages. Generated fixtures, fitted models, C scratch outputs, and
plots remain ignored under `artifacts/ml/`.

Use seed 339 and 12 synthetic acquisition groups, each containing ten non-overlapping one-second
windows per provisional mode. The manifest marks source/labels/time order as temporary synthetic and
units as provisional g. This generator order is not official acquisition chronology or diagnostic truth.
The chronological test holds out the last four groups; the seeded random comparison also holds out
four complete groups. No group crosses partitions. Each tree uses float32 RMS/peak and depth at most 3.
Report normal/imbalance/loose confusion matrices, macro F1 with zero_division=0, and always-normal
results on the identical corresponding test partitions. These numbers check pipeline operation only.

Host-only C export preserves learned double thresholds (17 significant digits), <= routing, float32
inputs, and explicit sklearn class mapping. Host parity includes held-out vectors and node-reaching
float32 threshold probes; reference rows used to construct probes do not change held-out evaluation.
Notebook outputs/execution counts must be cleared after local execution and before committing.
Actual ESP32 parity and official-data readiness remain separate activation gates.

```bash
# POSIX (Linux/macOS):
python3 -m venv artifacts/venvs/ml
artifacts/venvs/ml/bin/python -m pip install -r ml/requirements.txt
artifacts/venvs/ml/bin/python -m ml.train --output artifacts/ml/pre-th5-scaffold
artifacts/venvs/ml/bin/python -m unittest discover -s ml/tests -p 'test_*.py' -v

# Windows (PowerShell + uv + MinGW/MSYS2 gcc):
uv venv --python 3.12 artifacts/venvs/ml
uv pip install --python artifacts/venvs/ml/Scripts/python.exe -r ml/requirements.txt
artifacts\venvs\ml\Scripts\python.exe -m ml.train --output artifacts/ml/nhat-review
artifacts\venvs\ml\Scripts\python.exe -m unittest discover -s ml/tests -p 'test_*.py' -v
```
