import csv
import ctypes
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import numpy as np
from sklearn.tree import DecisionTreeClassifier

from ml.export_tree import CLASS_IDS, boundary_vectors, export_tree, verify_host_parity


def read_parity(directory):
    with (Path(directory) / "parity.csv").open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


class ExportTests(unittest.TestCase):
    def test_subset_class_mapping_and_peak_feature_order(self):
        X = np.array([[0.2, 0.5], [0.2, 0.6], [0.2, 1.2], [0.2, 1.4]], dtype=np.float32)
        model = DecisionTreeClassifier(max_depth=3, random_state=339).fit(X, ["normal", "normal", "loose", "loose"])
        self.assertEqual(model.classes_.tolist(), ["loose", "normal"])
        self.assertEqual(model.tree_.feature[0], 1)
        with tempfile.TemporaryDirectory(prefix="ce339-export-") as directory:
            result = verify_host_parity(model, X, directory)
            rows = read_parity(directory)
            self.assertEqual([int(row["host_c_class"]) for row in rows[:4]], [0, 0, 2, 2])
            self.assertEqual(result["agreement_rate"], 1.0)
            self.assertEqual(result["class_ids"], CLASS_IDS)
            self.assertFalse(result["model_ready"])
            self.assertEqual(result["esp32_parity"], "NOT RUN")
            self.assertIn("(double)peak <=", (Path(directory) / "synthetic_tree.c").read_text())
            self.assertEqual(json.loads((Path(directory) / "parity.json").read_text()), result)
            for row in rows:
                self.assertEqual(row["model_sha256"], result["model_sha256"])
                self.assertEqual(row["export_sha256"], result["export_sha256"])

    def test_double_threshold_and_float32_coercion(self):
        low = np.nextafter(np.float32(2), np.float32(np.inf), dtype=np.float32)
        high = np.nextafter(low, np.float32(np.inf), dtype=np.float32)
        X = np.array([[low, 10], [low, 10], [high, 10], [high, 10]], dtype=np.float32)
        model = DecisionTreeClassifier(max_depth=1, random_state=339).fit(X, ["normal", "normal", "loose", "loose"])
        threshold = float(model.tree_.threshold[0])
        self.assertEqual(model.get_depth(), 1)
        self.assertEqual(threshold, (float(low) + float(high)) / 2)
        self.assertGreater(float(np.float32(threshold)), threshold)
        held_out = np.array([[threshold, 10]], dtype=np.float64)
        with tempfile.TemporaryDirectory(prefix="ce339-threshold-") as directory:
            result = verify_host_parity(model, held_out, directory, X_reference=X)
            source = (Path(directory) / "synthetic_tree.c").read_text()
            self.assertIn(f"(double)rms <= {threshold:.17g}", source)
            rows = read_parity(directory)
            self.assertEqual(int(rows[0]["host_c_class"]), 2)
            nearest = next(row for row in rows if row["kind"] == "nearest")
            self.assertEqual(nearest["target_branch"], "right")
            self.assertEqual(int(nearest["expected_python_class"]), 2)
            self.assertEqual(result["agreement_rate"], 1.0)

    def test_every_node_has_reaching_probes_on_both_branches(self):
        rms = np.linspace(0.1, 1.6, 16, dtype=np.float32)
        X = np.column_stack((rms, np.full_like(rms, 2)))
        labels = ["normal" if value < 0.4 or value > 1.2 else "imbalance" if value < 0.8 else "loose" for value in rms]
        model = DecisionTreeClassifier(max_depth=3, random_state=339).fit(X, labels)
        probes = boundary_vectors(model, X)
        internal = np.flatnonzero(model.tree_.children_left != model.tree_.children_right)
        self.assertGreater(len(internal), 1)
        self.assertEqual({row["node_id"] for row in probes}, set(internal))
        for node in internal:
            selected = [row for row in probes if row["node_id"] == node]
            self.assertEqual({row["target_branch"] for row in selected}, {"left", "right"})
            nearest = np.float32(model.tree_.threshold[node])
            expected = {"nearest": nearest,
                        "below": np.nextafter(nearest, np.float32(-np.inf), dtype=np.float32),
                        "above": np.nextafter(nearest, np.float32(np.inf), dtype=np.float32)}
            for row in selected:
                vector = np.array([[row["rms"], row["peak"]]], dtype=np.float32)
                self.assertIn(node, model.decision_path(vector).indices)
                self.assertEqual(vector[0, model.tree_.feature[node]], expected[row["kind"]])
        with tempfile.TemporaryDirectory(prefix="ce339-nodes-") as directory:
            result = verify_host_parity(model, X[::2], directory, X_reference=X)
            self.assertEqual(result["covered_nodes"], internal.tolist())
            self.assertEqual(result["agreement_count"], result["vector_count"])
        incomplete = next(row for row in X if set(internal) - set(model.decision_path(row.reshape(1, 2)).indices))
        with self.assertRaisesRegex(ValueError, "no witness"):
            boundary_vectors(model, incomplete.reshape(1, 2))

    def test_constant_leaf_uses_learned_argmax_and_single_class_id(self):
        X = np.array([[0.2, 1], [0.2, 1]], dtype=np.float32)
        for labels, expected in ((["loose", "normal"], 2), (["imbalance", "imbalance"], 1)):
            model = DecisionTreeClassifier(max_depth=3, random_state=339).fit(X, labels)
            with tempfile.TemporaryDirectory(prefix="ce339-leaf-") as directory:
                result = verify_host_parity(model, X, directory)
                self.assertEqual(result["boundary_vector_count"], 0)
                rows = read_parity(directory)
                self.assertEqual([int(row["host_c_class"]) for row in rows], [expected, expected])

    def test_rejects_unsupported_models_and_nonfinite_features(self):
        with tempfile.TemporaryDirectory(prefix="ce339-invalid-") as directory:
            for X, labels in ((np.zeros((2, 3)), ["normal", "loose"]),
                              (np.zeros((2, 2)), [0, 1])):
                model = DecisionTreeClassifier(max_depth=3).fit(X, labels)
                with self.assertRaises(ValueError):
                    export_tree(model, Path(directory) / "invalid.c")
            X = np.column_stack((np.arange(16), np.ones(16))).astype(np.float32)
            model = DecisionTreeClassifier(max_depth=4).fit(X, ["normal", "loose"] * 8)
            self.assertEqual(model.get_depth(), 4)
            with self.assertRaises(ValueError):
                export_tree(model, Path(directory) / "invalid.c")
            model = DecisionTreeClassifier(max_depth=3).fit(X, ["normal"] * len(X))
            with self.assertRaisesRegex(ValueError, "finite"):
                verify_host_parity(model, [[np.nan, 1]], directory)

    def test_custom_parity_source_and_identical_leaf_pruning(self):
        X = np.array(
            [[0.05, 0.10]] * 8 + [[0.12, 0.20]] * 2 + [[0.12, 0.20]] + [[0.25, 0.50]] * 3,
            dtype=np.float32,
        )
        y = ["normal"] * 10 + ["imbalance"] + ["loose"] * 3
        model = DecisionTreeClassifier(max_depth=3, random_state=339).fit(X, y)
        self.assertGreater(int(model.tree_.node_count), 3)
        with tempfile.TemporaryDirectory(prefix="ce339-prune-") as directory:
            root = Path(directory)
            result = verify_host_parity(model, X, root, source="official simulated TH5 dataset")
            self.assertEqual(result["source"], "official simulated TH5 dataset")
            self.assertEqual(json.loads((root / "parity.json").read_text())["source"], "official simulated TH5 dataset")
            unpruned = (root / "synthetic_tree.c").read_text()
            pruned_path = root / "pruned_tree.c"
            export_tree(model, pruned_path, prune_identical_leaves=True)
            pruned = pruned_path.read_text()
            self.assertLess(pruned.count("if ((double)"), unpruned.count("if ((double)"))
            self.assertIn("return 0;", pruned)
            self.assertIn("return 2;", pruned)
            is_windows = sys.platform == "win32"
            lib_path = root / ("pruned_tree.dll" if is_windows else "pruned_tree.so")
            cmd = ["gcc", "-std=c11", "-Wall", "-Wextra", "-Werror", "-O2"]
            if not is_windows:
                cmd.append("-fPIC")
            subprocess.run([*cmd, "-shared", str(pruned_path), "-o", str(lib_path), "-lm"], check=True)
            lib = ctypes.CDLL(str(lib_path.resolve()))
            try:
                fn = lib.synthetic_tree_predict
                fn.argtypes = [ctypes.c_float, ctypes.c_float]
                fn.restype = ctypes.c_int8
                expected = [CLASS_IDS[label] for label in model.predict(X)]
                actual = [int(fn(float(r), float(p))) for r, p in X]
                self.assertEqual(actual, expected)
            finally:
                if is_windows:
                    import _ctypes
                    _ctypes.FreeLibrary(lib._handle)


if __name__ == "__main__":
    unittest.main()
