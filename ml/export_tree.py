"""Faithful C export and host parity for the baseline and FFT decision trees."""
import argparse
import csv
import ctypes
import hashlib
import json
from pathlib import Path
import subprocess
import sys

import numpy as np
from sklearn.tree import DecisionTreeClassifier
from sklearn.utils.validation import check_is_fitted

CLASS_IDS = {"normal": 0, "imbalance": 1, "loose": 2}
FEATURES = ("rms", "peak")


def _validate_model(model, features):
    if not isinstance(model, DecisionTreeClassifier):
        raise ValueError("Export requires a fitted DecisionTreeClassifier")
    check_is_fitted(model, "tree_")
    if model.n_features_in_ != len(features) or model.n_outputs_ != 1 or model.get_depth() > 3:
        raise ValueError("Export requires the declared features, one output, and depth <= 3")
    if hasattr(model, "feature_names_in_") and tuple(model.feature_names_in_) != features:
        raise ValueError("Unexpected feature order")
    if any(not isinstance(label, str) or label not in CLASS_IDS for label in model.classes_):
        raise ValueError("Classes must be normal, imbalance, or loose strings")
    tree = model.tree_
    internal = tree.children_left != tree.children_right
    if not np.isfinite(tree.threshold[internal]).all() or not np.isin(tree.feature[internal], range(len(features))).all():
        raise ValueError("Unsupported tree thresholds or feature indices")


def _features(values, name, features):
    matrix = np.asarray(values, dtype=np.float32)
    if matrix.ndim != 2 or matrix.shape[1] != len(features) or not len(matrix) or not np.isfinite(matrix).all():
        raise ValueError(f"{name} must contain finite float32 rows with the declared feature count")
    return matrix


def _model_spec(model, features):
    tree = model.tree_
    return {
        "features": list(features), "input_dtype": "float32", "classes": model.classes_.tolist(),
        "class_ids": CLASS_IDS, "children_left": tree.children_left.tolist(),
        "children_right": tree.children_right.tolist(), "feature": tree.feature.tolist(),
        "threshold": tree.threshold.tolist(), "value": tree.value.tolist(),
    }


def _sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def export_tree(model, path, *, firmware=False, features=FEATURES, prune_identical_leaves=False):
    """Write threshold-equivalent C for the harness or ESP32 model interface."""
    _validate_model(model, features)
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tree = model.tree_

    def constant_label(node):
        if tree.children_left[node] == tree.children_right[node]:
            return model.classes_[int(np.argmax(tree.value[node, 0]))]
        left = constant_label(int(tree.children_left[node]))
        right = constant_label(int(tree.children_right[node]))
        return left if left is not None and left == right else None

    def emit(node, indent):
        padding = " " * indent
        if tree.children_left[node] == tree.children_right[node]:
            label = model.classes_[int(np.argmax(tree.value[node, 0]))]
            return [f"{padding}return {CLASS_IDS[label]};"]
        if prune_identical_leaves:
            label = constant_label(node)
            if label is not None:
                return [f"{padding}return {CLASS_IDS[label]};"]
        threshold = format(float(tree.threshold[node]), ".17g")
        if "." not in threshold and "e" not in threshold.lower():
            threshold += ".0"
        feature = features[int(tree.feature[node])]
        lines = [f"{padding}if ((double){feature} <= {threshold}) {{"]
        lines.extend(emit(int(tree.children_left[node]), indent + 2))
        lines.append(f"{padding}}} else {{")
        lines.extend(emit(int(tree.children_right[node]), indent + 2))
        lines.append(f"{padding}}}")
        return lines

    arguments = ", ".join(f"float {feature}" for feature in features)
    finite = " || ".join(f"!isfinite({feature})" for feature in features)
    lines = [
        "/* Temporary synthetic fixture model: host checks only. */",
        "#include <math.h>", "#include <stdint.h>", "",
        f"int8_t synthetic_tree_predict({arguments}) {{",
        f"  if ({finite}) return -1;",
        *emit(0, 2), "}", "",
    ]
    if firmware:
        prefix = "" if features == FEATURES else "fft_"
        lines[:3] = ["/* Generated from the official TH5 temporal training partition. */",
                     f'#include "{prefix}model.h"', "#include <math.h>"]
        lines[4] = f"bool {prefix}model_is_ready(void) {{ return true; }}\n\nint8_t {prefix}model_predict({arguments}) {{"
    path.write_text("\n".join(lines), encoding="utf-8")
    specification = json.dumps(_model_spec(model, features), sort_keys=True, separators=(",", ":")).encode()
    return {
        "model_sha256": hashlib.sha256(specification).hexdigest(),
        "model_hash_method": "sha256 of canonical learned-tree JSON",
        "export_sha256": _sha256(path), "threshold_significant_digits": 17,
        "input_dtype": "float32", "comparison_dtype": "double", "class_ids": dict(CLASS_IDS),
    }


def boundary_vectors(model, X_reference, *, features=FEATURES):
    """Probe each node near its threshold using an actual acquisition-path witness."""
    _validate_model(model, features)
    reference = _features(X_reference, "X_reference", features)
    paths = model.decision_path(reference).tocsc()
    tree = model.tree_
    vectors = []
    for node in np.flatnonzero(tree.children_left != tree.children_right):
        witnesses = paths.indices[paths.indptr[node]:paths.indptr[node + 1]]
        if not len(witnesses):
            raise ValueError(f"X_reference has no witness for internal node {node}")
        witness = reference[int(witnesses[0])]
        threshold = float(tree.threshold[node])
        nearest = np.float32(threshold)
        probes = (
            ("below", np.nextafter(nearest, np.float32(-np.inf), dtype=np.float32)),
            ("nearest", nearest),
            ("above", np.nextafter(nearest, np.float32(np.inf), dtype=np.float32)),
        )
        branches = set()
        for kind, probe in probes:
            vector = witness.copy()
            vector[int(tree.feature[node])] = probe
            if not np.isfinite(vector).all():
                continue
            if node not in model.decision_path(vector.reshape(1, -1)).indices:
                continue  # An adjacent probe can lie beyond an ancestor's narrower interval.
            branch = "left" if float(probe) <= threshold else "right"
            branches.add(branch)
            vectors.append({
                "vector_id": f"boundary_n{node}_{kind}", "source": "boundary", "node_id": int(node),
                "kind": kind, "target_branch": branch,
                **dict(zip(features, map(float, vector), strict=True)),
            })
        if branches != {"left", "right"}:
            raise ValueError(f"Threshold probes do not cover both branches of internal node {node}")
    return vectors


def verify_host_parity(model, X_test, output_dir, *, X_reference=None, features=FEATURES,
                       source="temporary synthetic fixture"):
    """Require held-out and node-boundary host parity; this is not ESP32 parity."""
    _validate_model(model, features)
    held_out = _features(X_test, "X_test", features)
    reference = held_out if X_reference is None else _features(X_reference, "X_reference", features)
    vectors = [
        {"vector_id": f"heldout_{index:05d}", "source": "held_out", "node_id": "",
         "kind": "held_out", "target_branch": "", **dict(zip(features, map(float, row), strict=True))}
        for index, row in enumerate(held_out)
    ]
    boundaries = boundary_vectors(model, reference, features=features)
    vectors.extend(boundaries)
    directory = Path(output_dir)
    directory.mkdir(parents=True, exist_ok=True)
    c_source = directory / "synthetic_tree.c"
    metadata = export_tree(model, c_source, features=features)
    is_windows = sys.platform == "win32"
    library_path = directory / ("synthetic_tree.dll" if is_windows else "synthetic_tree.so")
    compile_cmd = ["gcc", "-std=c11", "-Wall", "-Wextra", "-Werror", "-O2"]
    if not is_windows:
        compile_cmd.append("-fPIC")
    compile_cmd.extend(["-shared", str(c_source), "-o", str(library_path), "-lm"])
    subprocess.run(compile_cmd, check=True)
    library = ctypes.CDLL(str(library_path.resolve()))
    try:
        predict = library.synthetic_tree_predict
        predict.argtypes = [ctypes.c_float] * len(features)
        predict.restype = ctypes.c_int8
        matrix = np.asarray([[row[feature] for feature in features] for row in vectors], dtype=np.float32)
        expected = model.predict(matrix)
        branch_coverage = {}
        for row, label in zip(vectors, expected):
            row["expected_python_class"] = CLASS_IDS[label]
            row["host_c_class"] = int(predict(*(row[feature] for feature in features)))
            row["agreement"] = int(row["expected_python_class"] == row["host_c_class"])
            row["model_sha256"] = metadata["model_sha256"]
            row["export_sha256"] = metadata["export_sha256"]
            if row["source"] == "boundary":
                counts = branch_coverage.setdefault(str(row["node_id"]), {"left": 0, "right": 0})
                counts[row["target_branch"]] += 1
    finally:
        if is_windows:
            import _ctypes
            _ctypes.FreeLibrary(library._handle)
    with (directory / "parity.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(vectors[0]))
        writer.writeheader()
        writer.writerows(vectors)
    agreement_count = sum(row["agreement"] for row in vectors)
    result = {
        **metadata, "source": source, "esp32_parity": "NOT RUN",
        "model_ready": False, "vector_count": len(vectors), "held_out_vector_count": len(held_out),
        "boundary_vector_count": len(boundaries), "agreement_count": agreement_count,
        "agreement_rate": agreement_count / len(vectors), "node_count": int(model.tree_.node_count),
        "covered_nodes": sorted(int(node) for node in branch_coverage), "branch_coverage": branch_coverage,
        "shared_library_sha256": _sha256(library_path),
    }
    (directory / "parity.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    if agreement_count != len(vectors):
        raise AssertionError(f"Host C/Python parity failed: {agreement_count}/{len(vectors)}")
    return result


def main():
    import joblib

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    scratch = Path(__file__).resolve().parents[1] / "artifacts/ml"
    if not args.model.resolve().is_relative_to(scratch) or not args.output.resolve().is_relative_to(scratch):
        parser.error("Load locally generated models and write C only under ignored artifacts/ml")
    print(json.dumps(export_tree(joblib.load(args.model), args.output), indent=2))


if __name__ == "__main__":
    main()
