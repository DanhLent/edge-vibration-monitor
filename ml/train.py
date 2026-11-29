"""Train/evaluate the temporary synthetic scaffold without deploying a model."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import platform

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import sklearn
from sklearn.metrics import confusion_matrix, f1_score
from sklearn.model_selection import GroupShuffleSplit
from sklearn.tree import DecisionTreeClassifier

from ml.fixtures import CLASSES, FEATURES, generate_fixture, load_fixture

ROOT = Path(__file__).resolve().parents[1]


def make_splits(data, seed=339):
    groups = data["groups"]
    ordered_groups = np.unique(groups)
    if len(ordered_groups) != 12:
        raise ValueError("The pre-TH5 comparison requires twelve complete fixture groups")
    temporal = (np.flatnonzero(np.isin(groups, ordered_groups[:8])),
                np.flatnonzero(np.isin(groups, ordered_groups[8:])))
    random_split = next(GroupShuffleSplit(n_splits=1, test_size=4, random_state=seed)
                        .split(data["X"], data["y"], groups))
    return {"temporal": temporal, "random_grouped": random_split}


def train_tree(X, y, seed=339, *, class_weight=None):
    model = DecisionTreeClassifier(max_depth=3, random_state=seed, class_weight=class_weight)
    return model.fit(np.asarray(X, dtype=np.float32), y)


def evaluate(model, X, y):
    prediction = model.predict(np.asarray(X, dtype=np.float32))
    baseline = np.full(len(y), "normal")
    def metrics(values):
        return {"macro_f1": float(f1_score(y, values, labels=CLASSES, average="macro", zero_division=0)),
                "confusion_matrix": confusion_matrix(y, values, labels=CLASSES).tolist()}
    return {"tree": metrics(prediction), "always_normal": metrics(baseline),
            "class_support": {label: int(np.count_nonzero(y == label)) for label in CLASSES}}


def _plot_confusion(result, path, split_name, *, official=False):
    fig, axes = plt.subplots(1, 2, figsize=(9, 4), layout="constrained")
    for axis, key in zip(axes, ("tree", "always_normal")):
        matrix = np.asarray(result[key]["confusion_matrix"])
        axis.imshow(matrix, cmap="Blues", vmin=0, vmax=max(1, int(matrix.max())))
        axis.set(xticks=range(3), yticks=range(3), xticklabels=CLASSES, yticklabels=CLASSES,
                 xlabel="Predicted class", ylabel="Dataset class",
                 title=f"{key}: macro F1={result[key]['macro_f1']:.3f}")
        for row in range(3):
            for column in range(3):
                axis.text(column, row, str(matrix[row, column]), ha="center", va="center",
                          color="white" if matrix[row, column] > matrix.max() / 2 else "black")
    source = "Official simulated TH5" if official else "Temporary synthetic fixture"
    fig.suptitle(f"{source} · {split_name.replace('_', ' ')}", fontsize=11)
    fig.savefig(path, dpi=150)
    plt.close(fig)


def run_pipeline(output_dir, seed=339):
    from ml.export_tree import verify_host_parity

    output_dir = Path(output_dir).resolve()
    if not output_dir.is_relative_to(ROOT / "artifacts/ml"):
        raise ValueError("Generated data/models must stay under ignored artifacts/ml")
    output_dir.mkdir(parents=True, exist_ok=True)
    fixture_path = output_dir / "synthetic_features.csv"
    manifest = generate_fixture(fixture_path, seed)
    data = load_fixture(fixture_path)
    results = {"source": "temporary_synthetic", "official_th5": False,
               "deployment_ready": False, "esp32_parity_verified": False,
               "seed": seed, "feature_order": list(FEATURES), "class_order": list(CLASSES),
               "dataset": manifest,
               "versions": {"python": platform.python_version(), "numpy": np.__version__,
                            "scikit_learn": sklearn.__version__}, "splits": {}}
    csv_rows = []
    for name, (train_indices, test_indices) in make_splits(data, seed).items():
        folder = output_dir / name
        folder.mkdir(exist_ok=True)
        model = train_tree(data["X"][train_indices], data["y"][train_indices], seed)
        model_path = folder / "tree.joblib"
        joblib.dump(model, model_path)
        result = evaluate(model, data["X"][test_indices], data["y"][test_indices])
        result.update({"train_groups": np.unique(data["groups"][train_indices]).tolist(),
                       "test_groups": np.unique(data["groups"][test_indices]).tolist(),
                       "train_rows": len(train_indices), "test_rows": len(test_indices),
                       "tree_depth": model.get_depth(),
                       "model_artifact_sha256": hashlib.sha256(model_path.read_bytes()).hexdigest(),
                       "figure": f"{name}/confusion.png"})
        result["host_parity"] = verify_host_parity(model, data["X"][test_indices], folder,
                                                   X_reference=data["X"])
        _plot_confusion(result, folder / "confusion.png", name)
        results["splits"][name] = result
        for classifier in ("tree", "always_normal"):
            csv_rows.append({"source": "temporary_synthetic", "split": name,
                             "classifier": classifier, "macro_f1": result[classifier]["macro_f1"],
                             "test_rows": len(test_indices), "tree_depth": model.get_depth(),
                             "dataset_sha256": manifest["sha256"]})
    with (output_dir / "metrics.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=tuple(csv_rows[0]))
        writer.writeheader()
        writer.writerows(csv_rows)
    (output_dir / "results.json").write_text(json.dumps(results, indent=2) + "\n")
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "artifacts/ml/pre-th5-scaffold")
    parser.add_argument("--seed", type=int, default=339)
    args = parser.parse_args()
    result = run_pipeline(args.output, args.seed)
    print(json.dumps({"source": result["source"], "deployment_ready": False,
                      "output": str(args.output), "splits": result["splits"]}, indent=2))


if __name__ == "__main__":
    main()
