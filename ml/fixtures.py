"""Generate and validate reproducible pre-TH5 synthetic feature fixtures."""
import csv
import hashlib
import json
from pathlib import Path

import numpy as np


CLASSES = ("normal", "imbalance", "loose")
FEATURES = ("rms", "peak")
SOURCE = "temporary_synthetic"
UNITS = "g_provisional"
SAMPLE_HZ = 1000
GROUP_COUNT = 12
WINDOWS_PER_MODE = 10
COLUMNS = ("source", "units", "group_id", "group_order", "window_order",
           "synthetic_start_s", "label", "rms", "peak")


def generate_fixture(path, seed=339):
    """Write independent groups containing all three provisional waveform modes."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(seed)
    time_us = np.arange(SAMPLE_HZ, dtype=np.int64) * (1_000_000 // SAMPLE_HZ)
    phase = 2 * np.pi * 25 * time_us / 1_000_000
    sine = np.sin(phase)
    waveforms = {
        "normal": 0.10 * sine,
        "imbalance": 0.40 * sine,
        "loose": 0.20 * sine + 0.10 * np.sin(2 * phase)
                 + np.where(time_us % 100_000 < 3000, 0.80, 0.0),
    }
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=COLUMNS)
        writer.writeheader()
        for group in range(GROUP_COUNT):
            group_scale = 1 + 0.008 * (group - (GROUP_COUNT - 1) / 2)
            for mode_index, label in enumerate(CLASSES):
                for offset in range(WINDOWS_PER_MODE):
                    window = mode_index * WINDOWS_PER_MODE + offset
                    samples = (waveforms[label] * group_scale * rng.uniform(0.95, 1.05)
                               + rng.uniform(-0.005, 0.005, SAMPLE_HZ)).astype(np.float32)
                    rms = np.float32(np.sqrt(np.mean(samples.astype(np.float64) ** 2)))
                    peak = np.max(np.abs(samples))
                    writer.writerow({
                        "source": SOURCE, "units": UNITS, "group_id": f"fixture-{group:02d}",
                        "group_order": group, "window_order": window,
                        "synthetic_start_s": group * len(CLASSES) * WINDOWS_PER_MODE + window,
                        "label": label, "rms": format(float(rms), ".9g"),
                        "peak": format(float(peak), ".9g"),
                    })
    manifest = {
        "source": SOURCE, "official_th5": False, "units": UNITS, "seed": seed,
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "feature_order": list(FEATURES), "class_order": list(CLASSES),
        "sample_hz": SAMPLE_HZ, "window_seconds": 1, "group_count": GROUP_COUNT,
        "windows_per_mode_per_group": WINDOWS_PER_MODE,
        "row_count": GROUP_COUNT * len(CLASSES) * WINDOWS_PER_MODE,
        "order": "Generated group/window sequence; no real acquisition timestamps",
        "features": "RMS=sqrt(sum(x*x)/N); peak=max(abs(x)); float32 outputs",
        "preprocessing": "No gravity/DC removal; provisional synthetic X-axis inputs",
        "waveforms": "25 Hz sine: 0.10/0.40 g; loose 0.20 g + 0.10 g harmonic + 0.80 g/3 ms impulses every 100 ms",
        "variation": "Group scale 0.956..1.044; window scale 0.95..1.05; bounded noise +/-0.005 g",
        "limitations": "Pipeline/export exercise only; not measured data or diagnosis validation",
    }
    path.with_suffix(".manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    return manifest


def load_fixture(path):
    """Reject private/official data and inconsistent synthetic grouping or features."""
    path = Path(path)
    manifest = json.loads(path.with_suffix(".manifest.json").read_text())
    if manifest.get("source") != SOURCE or manifest.get("official_th5") is not False:
        raise ValueError("This scaffold accepts only explicitly temporary synthetic fixtures")
    if (manifest.get("units") != UNITS or manifest.get("feature_order") != list(FEATURES)
            or manifest.get("class_order") != list(CLASSES) or manifest.get("sample_hz") != SAMPLE_HZ):
        raise ValueError("Fixture manifest does not match provisional units/features/classes/rate")
    if manifest.get("sha256") != hashlib.sha256(path.read_bytes()).hexdigest():
        raise ValueError("Fixture SHA-256 does not match its manifest")
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        if tuple(reader.fieldnames or ()) != COLUMNS:
            raise ValueError("Unexpected synthetic fixture columns")
        rows = list(reader)
    if not rows or len(rows) != manifest.get("row_count"):
        raise ValueError("Fixture row count does not match its manifest")
    X = np.asarray([[float(row[name]) for name in FEATURES] for row in rows], dtype=np.float32)
    if not np.isfinite(X).all() or (X < 0).any() or (X[:, 1] < X[:, 0]).any():
        raise ValueError("RMS/peak must be finite and satisfy 0 <= RMS <= peak")
    keys = set()
    groups = []
    windows = []
    for row in rows:
        group, window = int(row["group_order"]), int(row["window_order"])
        key = (group, window)
        if (row["source"] != SOURCE or row["units"] != UNITS or row["label"] not in CLASSES
                or row["group_id"] != f"fixture-{group:02d}" or key in keys):
            raise ValueError("Invalid fixture source, units, label or group/window identity")
        if not 0 <= group < GROUP_COUNT or not 0 <= window < len(CLASSES) * WINDOWS_PER_MODE:
            raise ValueError("Fixture grouping is outside the generated schedule")
        if row["label"] != CLASSES[window // WINDOWS_PER_MODE]:
            raise ValueError("Fixture mode does not match its window schedule")
        if int(row["synthetic_start_s"]) != group * len(CLASSES) * WINDOWS_PER_MODE + window:
            raise ValueError("Invalid generated timing; windows must not overlap")
        keys.add(key)
        groups.append(group)
        windows.append(window)
    expected_rows = GROUP_COUNT * len(CLASSES) * WINDOWS_PER_MODE
    if list(zip(groups, windows)) != sorted(keys) or len(keys) != expected_rows:
        raise ValueError("Fixture must contain complete groups in generated chronological order")
    return {"X": X, "y": np.asarray([row["label"] for row in rows]),
            "groups": np.asarray(groups), "window_order": np.asarray(windows),
            "manifest": manifest}
