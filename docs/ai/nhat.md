# Nhat — AI assistance

## 2026-11-29 — ML/FFT review, Windows parity fixes, and notebook adaptation

- **Adopted reference**: started from Danh's AI-assisted local ML/FFT handoff (`artifacts/handoff/nhat/advanced` from the shared review bundle) on branch `nhat/ml-baseline` merged with `origin/main` (`91c13d4`).
- **Human review & decisions**: inspected the baseline depth-<=3 tree (`rms_x`, `peak_x`), FFT-augmented tree (`p1x`, `p2x`), C export logic, and locked temporal vs grouped-random split results; opted to preserve byte-identical default `ml/generated/model.c` and `ml/generated/fft_model.c` exports while fixing host parity portability and expanding the training notebook for oral assessment.
- **AI-assisted modifications**:
  - `ml/export_tree.py`: added Windows `.dll` compilation and explicit `_ctypes.FreeLibrary` handle cleanup in `verify_host_parity`, added configurable `source` metadata (removing the hardcoded synthetic label for TH5/probe runs), and added optional `prune_identical_leaves=False` in `export_tree`.
  - `ml/th5.py`, `ml/th5_fft.py`: passed accurate dataset/probe `source` strings to `verify_host_parity`.
  - `ml/train.py`: added optional `class_weight` parameter to `train_tree`.
  - `ml/tests/test_export.py`, `ml/tests/test_pipeline.py`: added unit tests for custom parity `source`, identical-leaf pruning compilation/execution parity, and `class_weight="balanced"`.
  - `ml/training.ipynb`: upgraded into a cleared-output analysis notebook covering TH5 burst structure, temporal feature-drift inspection, baseline vs `class_weight="balanced"`, FFT tree comparison, and C export checks.
  - `docs/ml.md`, `ml/README.md`, `STATE.md`: documented cross-platform setup and accurate provenance.
- **Local verification**: ran `artifacts\venvs\ml\Scripts\python.exe -m unittest discover -s ml/tests -p "test_*.py" -v`, `artifacts\venvs\ml\Scripts\python.exe -m ml.train --output artifacts/ml/nhat-review`, `nbformat` validation (all outputs cleared), baseline Python tests, `node scripts/check_dashboard.js`, and `scripts/check_commits.py`.
- **Limits & pending gates**: Nhat accepted the GitHub collaborator write invitation (`@GreeenyB`), while `TH5_HocMay.zip` is not yet stored on Nhat's local machine—so local replay of `ml.th5` and `ml.th5_fft` and PR review/merge remain pending. Tracked TH5/QEMU/Wokwi summary files in `deliverables/measurements/th5-*` and `ml/generated/` come from Danh's reference run.
