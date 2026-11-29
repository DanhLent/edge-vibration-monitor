"""Compare the two TH5 trees on the same locked partitions and export FFT inference."""
import argparse
import json
from pathlib import Path

import numpy as np
from sklearn.metrics import f1_score

from ml.export_tree import FEATURES, export_tree, verify_host_parity
from ml.th5 import CLASSES, COLUMNS, ROOT, SEED, load_features, locked_splits
from ml.train import evaluate, train_tree

SPECTRAL_COLUMNS = (*COLUMNS, "p1x_x", "p2x_x")
SPECTRAL_FEATURES = (*FEATURES, "p1x", "p2x")


def score(tree, test, labels):
    metrics = evaluate(tree, test, labels)
    for name, predicted in (("tree", tree.predict(test)), ("always_normal", np.full(len(labels), "normal"))):
        metrics[name]["class_f1"] = f1_score(labels, predicted, labels=CLASSES,
                                             average=None, zero_division=0).tolist()
    return metrics


def run(archive, output):
    output = output.resolve()
    if not output.is_relative_to(ROOT / "artifacts/ml"):
        raise ValueError("Write private parity rows under artifacts/ml")
    output.mkdir(parents=True, exist_ok=True)
    matrix, labels, groups, digest = load_features(archive, SPECTRAL_COLUMNS)
    rng = np.random.default_rng(SEED)
    rms = rng.uniform(.03, .25, 6000)
    probes = np.column_stack((rms, rms+rng.uniform(.02, .45, len(rms)),
                              rng.uniform(0, .04, len(rms)), rng.uniform(0, .007, len(rms))))
    results = {"data_sha256": digest, "features": SPECTRAL_COLUMNS, "class_order": CLASSES, "seed": SEED,
               "temporal_test_start": "2026-04-13T00:00:00Z", "splits": {}}
    for name, (train, test) in locked_splits(labels, groups).items():
        baseline = train_tree(matrix[train,:2], labels[train], SEED)
        fft = train_tree(matrix[train], labels[train], SEED)
        results["splits"][name] = {
            "train_rows": len(train), "test_rows": len(test), "group_overlap": len(np.intersect1d(groups[train],groups[test])),
            "baseline": score(baseline, matrix[test,:2], labels[test]),
            "fft": score(fft, matrix[test], labels[test]),
            "baseline_depth": baseline.get_depth(), "fft_depth": fft.get_depth(),
        }
        parity = verify_host_parity(fft, matrix[test], output/name,
                                    X_reference=matrix[train], features=SPECTRAL_FEATURES,
                                    source="official simulated TH5 dataset")
        results["splits"][name]["host_matches"] = parity["agreement_count"]
        results["splits"][name]["host_vectors"] = parity["vector_count"]
        if name == "temporal":
            results["export"] = export_tree(fft, output/"fft_model.c", firmware=True, features=SPECTRAL_FEATURES)
            parity = verify_host_parity(fft, probes, output/"simulator", X_reference=probes,
                                        features=SPECTRAL_FEATURES, source="independent simulator probes")
            results["simulator_vectors"] = parity["vector_count"]
            export_tree(baseline, output/"model.c", firmware=True)
    (output/"results.json").write_text(json.dumps(results, indent=2)+"\n")
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    args = parser.parse_args()
    result = run(args.archive, ROOT/"artifacts/ml/fft")
    for name, metrics in result["splits"].items():
        print(name, *(f'{model} {metrics[model]["tree"]["macro_f1"]:.4f}' for model in ("baseline", "fft")),
              f'host {metrics["host_matches"]}/{metrics["host_vectors"]}')


if __name__ == "__main__":
    main()
