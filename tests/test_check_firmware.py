"""Regression tests for safe sketch export in scripts/check_firmware.py."""
import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from scripts import check_firmware

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "check_firmware.py"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class TestCheckFirmwareExport(unittest.TestCase):
    def _assert_exported_sketch(self, target: Path):
        files = sorted(p.name for p in target.iterdir() if p.is_file())
        self.assertEqual(len(files), 17, f"Expected 17 sketch files, got {len(files)}: {files}")
        self.assertNotIn("config.local.h", files)
        self.assertNotIn("config.local.h.example", files)
        for name in ("model.c", "fft_model.c"):
            self.assertEqual(
                sha256(target / name),
                sha256(ROOT / "ml" / "generated" / name),
                f"SHA-256 mismatch for {name}",
            )

    def test_export_to_nonexistent_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "new-sketch"
            check_firmware.stage_sketch(dest, with_trained_models=True)
            self._assert_exported_sketch(dest)

    def test_export_to_empty_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "empty-sketch"
            dest.mkdir()
            check_firmware.stage_sketch(dest, with_trained_models=True)
            self._assert_exported_sketch(dest)

    def test_refuses_non_empty_directory_and_preserves_contents(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "existing"
            dest.mkdir()
            sentinel = dest / "keep.txt"
            sentinel.write_text("do not delete", encoding="utf-8")

            proc = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT),
                    "--with-trained-models",
                    "--export-sketch",
                    str(dest),
                    "--skip-compile",
                ],
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn("not empty", proc.stderr)
            self.assertTrue(sentinel.is_file())
            self.assertEqual(sentinel.read_text(encoding="utf-8"), "do not delete")

    def test_refuses_file_symlink_and_protected_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)

            existing_file = tmp_path / "file.txt"
            existing_file.write_text("hello", encoding="utf-8")
            with self.assertRaises(ValueError):
                check_firmware.stage_sketch(existing_file, with_trained_models=False)

            real_dir = tmp_path / "real"
            real_dir.mkdir()
            symlink = tmp_path / "link"
            symlink.symlink_to(real_dir)
            with self.assertRaises(ValueError):
                check_firmware.stage_sketch(symlink, with_trained_models=False)

            for protected in (
                Path("/"),
                ROOT,
                ROOT.parent,
                ROOT / "firmware",
                ROOT / "firmware" / "nested",
                ROOT / "ml" / "generated",
            ):
                with self.assertRaises(ValueError, msg=f"Should reject {protected}"):
                    check_firmware.stage_sketch(protected, with_trained_models=False)


if __name__ == "__main__":
    unittest.main()
