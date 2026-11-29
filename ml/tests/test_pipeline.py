import csv
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

import numpy as np

from ml.fixtures import CLASSES, generate_fixture, load_fixture
from ml.train import evaluate, make_splits, train_tree


class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="ce339-synthetic-")
        self.addCleanup(self.temporary.cleanup)
        self.path = Path(self.temporary.name) / "features.csv"
        generate_fixture(self.path)
        self.data = load_fixture(self.path)

    def rewrite_rows(self, rows):
        with self.path.open("w", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=tuple(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        manifest_path = self.path.with_suffix(".manifest.json")
        manifest = json.loads(manifest_path.read_text())
        manifest["sha256"] = hashlib.sha256(self.path.read_bytes()).hexdigest()
        manifest_path.write_text(json.dumps(manifest))

    def test_reproducible_float32_features_and_complete_groups(self):
        other = Path(self.temporary.name) / "other.csv"
        manifest = generate_fixture(other)
        self.assertEqual(other.read_bytes(), self.path.read_bytes())
        self.assertFalse(manifest["official_th5"])
        self.assertEqual(self.data["X"].shape, (360, 2))
        self.assertEqual(self.data["X"].dtype, np.float32)
        self.assertTrue(np.all(self.data["X"][:, 1] >= self.data["X"][:, 0]))
        for group in range(12):
            labels = self.data["y"][self.data["groups"] == group]
            self.assertEqual({label: np.count_nonzero(labels == label) for label in CLASSES},
                             dict.fromkeys(CLASSES, 10))
        normal = self.data["X"][self.data["y"] == "normal"]
        self.assertAlmostEqual(float(normal[:, 0].mean()), 0.10 / np.sqrt(2), delta=0.002)
        generate_fixture(other, seed=340)
        self.assertNotEqual(other.read_bytes(), self.path.read_bytes())

    def test_group_splits_preserve_chronology_and_do_not_leak(self):
        splits = make_splits(self.data)
        temporal_train, temporal_test = splits["temporal"]
        self.assertEqual(np.unique(self.data["groups"][temporal_train]).tolist(), list(range(8)))
        self.assertEqual(np.unique(self.data["groups"][temporal_test]).tolist(), list(range(8, 12)))
        repeated = make_splits(self.data)
        for name, (train, test) in splits.items():
            self.assertEqual(len(train), 240)
            self.assertEqual(len(test), 120)
            self.assertFalse(set(self.data["groups"][train]) & set(self.data["groups"][test]))
            np.testing.assert_array_equal(train, repeated[name][0])
            np.testing.assert_array_equal(test, repeated[name][1])
            model = train_tree(self.data["X"][train], self.data["y"][train])
            self.assertLessEqual(model.get_depth(), 3)
            result = evaluate(model, self.data["X"][test], self.data["y"][test])
            self.assertEqual(result["class_support"], dict.fromkeys(CLASSES, 40))
            self.assertEqual(result["always_normal"]["confusion_matrix"],
                             [[40, 0, 0], [40, 0, 0], [40, 0, 0]])
            self.assertAlmostEqual(result["always_normal"]["macro_f1"], 1 / 6)

    def test_loader_rejects_corruption_official_source_and_invalid_features(self):
        original = self.path.read_text()
        self.path.write_text(original + "\n")
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            load_fixture(self.path)
        self.path.write_text(original)
        manifest_path = self.path.with_suffix(".manifest.json")
        manifest = json.loads(manifest_path.read_text())
        manifest["official_th5"] = True
        manifest_path.write_text(json.dumps(manifest))
        with self.assertRaisesRegex(ValueError, "temporary synthetic"):
            load_fixture(self.path)
        generate_fixture(self.path)
        with self.path.open(newline="") as handle:
            rows = list(csv.DictReader(handle))
        rows[0]["rms"] = "nan"
        self.rewrite_rows(rows)
        with self.assertRaisesRegex(ValueError, "finite"):
            load_fixture(self.path)

    def test_loader_rejects_duplicate_windows_and_changed_order(self):
        with self.path.open(newline="") as handle:
            rows = list(csv.DictReader(handle))
        rows[1] = dict(rows[0])
        self.rewrite_rows(rows)
        with self.assertRaisesRegex(ValueError, "identity"):
            load_fixture(self.path)
        generate_fixture(self.path)
        with self.path.open(newline="") as handle:
            rows = list(csv.DictReader(handle))
        rows[0], rows[1] = rows[1], rows[0]
        self.rewrite_rows(rows)
        with self.assertRaisesRegex(ValueError, "chronological"):
            load_fixture(self.path)

    def test_balanced_class_weight_respects_depth_limit(self):
        splits = make_splits(self.data)
        train, test = splits["temporal"]
        model = train_tree(self.data["X"][train], self.data["y"][train], class_weight="balanced")
        self.assertLessEqual(model.get_depth(), 3)
        result = evaluate(model, self.data["X"][test], self.data["y"][test])
        self.assertEqual(result["class_support"], dict.fromkeys(CLASSES, 40))


if __name__ == "__main__":
    unittest.main()
