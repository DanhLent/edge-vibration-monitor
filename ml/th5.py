"""Evaluate the official TH5 burst dataset and prepare private ESP32 parity vectors."""
import argparse
import csv
from datetime import datetime, timedelta, timezone
import hashlib
from io import TextIOWrapper
import json
from pathlib import Path
from zipfile import ZipFile

import numpy as np
from sklearn.metrics import f1_score
from sklearn.model_selection import GroupShuffleSplit

from ml.export_tree import CLASS_IDS, export_tree, verify_host_parity
from ml.train import _plot_confusion, evaluate, train_tree

ROOT = Path(__file__).resolve().parents[1]
SEED = 339
COLUMNS = ("rms_x", "peak_x")
CLASSES = tuple(CLASS_IDS)
MEMBER = "starter/data/pump_features.csv"
START = datetime(2026, 3, 2, tzinfo=timezone.utc)
CUTOFF = START + timedelta(days=42)


def load_features(archive, columns=COLUMNS):
    with ZipFile(archive) as source:
        data_hash = hashlib.sha256(source.read(MEMBER)).hexdigest()
        with source.open(MEMBER) as stream:
            rows = list(csv.DictReader(TextIOWrapper(stream, encoding="utf-8")))
    if len(rows) != 60 * 144 * 3:
        raise ValueError("Expected 60 TH5 days with 144 three-window bursts per day")
    dates = [datetime.fromisoformat(row["timestamp"]) for row in rows]
    for index, date in enumerate(dates):
        burst, offset = divmod(index, 3)
        if date != START + timedelta(minutes=burst * 10, seconds=offset):
            raise ValueError("Unexpected or missing TH5 timestamp")
    matrix = np.array([[float(row[key]) for key in columns] for row in rows], dtype=np.float32)
    labels = np.array([CLASSES[int(row["label"])] for row in rows])
    if not np.isfinite(matrix).all() or (matrix < 0).any() or (matrix[:, 1] < matrix[:, 0]).any():
        raise ValueError("Invalid TH5 feature values")
    return matrix, labels, np.arange(len(rows)) // 3, data_hash


def locked_splits(labels, groups):
    cutoff = (CUTOFF - START).days * 144
    temporal = np.flatnonzero(groups < cutoff), np.flatnonzero(groups >= cutoff)
    randomized = next(GroupShuffleSplit(n_splits=1, test_size=.3, random_state=SEED)
                      .split(groups, labels, groups))
    return {"temporal": temporal, "random_grouped": randomized}


def run(archive, output):
    output = output.resolve()
    if not output.is_relative_to(ROOT / "artifacts/ml"):
        raise ValueError("Write private TH5 results under artifacts/ml")
    output.mkdir(parents=True, exist_ok=True)
    matrix, labels, groups, data_hash = load_features(archive)
    results = {"source": "official simulated TH5 dataset", "sha256": data_hash,
               "features": COLUMNS, "class_order": CLASSES, "cutoff": CUTOFF.isoformat(),
               "seed": SEED, "splits": {}}
    for name, (train, test) in locked_splits(labels, groups).items():
        tree = train_tree(matrix[train], labels[train], SEED)
        predicted = tree.predict(matrix[test])
        metrics = evaluate(tree, matrix[test], labels[test])
        for label, values in (("tree", predicted), ("always_normal", np.full(len(test), "normal"))):
            metrics[label]["class_f1"] = f1_score(labels[test], values, labels=CLASSES,
                                                  average=None, zero_division=0).tolist()
        metrics.update(train_rows=len(train), test_rows=len(test), depth=tree.get_depth(),
                       group_overlap=len(np.intersect1d(groups[train], groups[test])))
        results["splits"][name] = metrics
        _plot_confusion(metrics, output / f"{name}.png", name, official=True)
        if name == "temporal":
            host = verify_host_parity(tree, matrix[test], output / "host", X_reference=matrix[train],
                                      source="official simulated TH5 dataset")
            results["host_parity"] = {key: host[key] for key in
                                      ("vector_count", "agreement_count", "boundary_vector_count")}
            results["model"] = export_tree(tree, output / "model.c", firmware=True)
            # Independent interpolated probes suitable for a hosted simulator binary.
            grid = np.array([(rms, peak) for rms in np.linspace(.02, .32, 120)
                             for peak in np.linspace(.03, .95, 120) if peak >= rms], dtype=np.float32)
            simulator = verify_host_parity(tree, grid, output / "simulator", X_reference=grid,
                                           source="independent simulator probes")
            results["simulator_parity"] = {key: simulator[key] for key in
                                           ("vector_count", "agreement_count", "boundary_vector_count")}
    (output / "results.json").write_text(json.dumps(results, indent=2) + "\n")
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path, help="Official TH5_HocMay.zip")
    parser.add_argument("--output", type=Path, default=ROOT / "artifacts/ml/th5")
    args = parser.parse_args()
    result = run(args.archive, args.output)
    for name, split in result["splits"].items():
        print(f'{name}: depth {split["depth"]}, tree macro F1 {split["tree"]["macro_f1"]:.4f}, '
              f'always-normal {split["always_normal"]["macro_f1"]:.4f}')
    print(f'Host parity {result["host_parity"]["agreement_count"]}/{result["host_parity"]["vector_count"]}')


if __name__ == "__main__":
    main()
