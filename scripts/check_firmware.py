"""Compile or export the Wokwi ESP32 sketch without modifying tracked source files."""
import argparse
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
TRAINED_MODELS = ("model.c", "fft_model.c")
IGNORED_FILES = {"config.local.h.example", "config.local.h"}


def validate_export_destination(destination: Path) -> Path:
    if not str(destination).strip():
        raise ValueError("Export destination path must not be empty.")
    if destination.is_symlink():
        raise ValueError(f"Refusing to export into a symlink: {destination}")

    resolved = destination.resolve()
    repo_root = ROOT.resolve()
    firmware_dir = (ROOT / "firmware").resolve()
    generated_dir = (ROOT / "ml" / "generated").resolve()

    if resolved == resolved.parent:
        raise ValueError(f"Refusing to export into filesystem root: {destination}")
    if resolved == repo_root or resolved in repo_root.parents:
        raise ValueError(f"Refusing to export into repository root or its parent: {destination}")
    if resolved == firmware_dir or firmware_dir in resolved.parents:
        raise ValueError(f"Refusing to export into source firmware directory: {destination}")
    if resolved == generated_dir or generated_dir in resolved.parents:
        raise ValueError(f"Refusing to export into generated models directory: {destination}")

    if destination.exists():
        if not destination.is_dir():
            raise ValueError(f"Export destination exists and is not a directory: {destination}")
        if any(destination.iterdir()):
            raise ValueError(
                f"Export destination is not empty: {destination}. "
                "Provide a new or empty directory to avoid overwriting existing files."
            )
    return destination


def stage_sketch(destination: Path, *, with_trained_models: bool) -> Path:
    target = validate_export_destination(destination)
    target.mkdir(parents=True, exist_ok=True)
    shutil.copytree(
        ROOT / "firmware",
        target,
        ignore=shutil.ignore_patterns(*sorted(IGNORED_FILES)),
        dirs_exist_ok=True,
    )
    if with_trained_models:
        for name in TRAINED_MODELS:
            shutil.copy2(ROOT / "ml" / "generated" / name, target / name)
    return target


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cli", default=str(ROOT / ".tools" / "arduino-cli"))
    parser.add_argument("--config", default=str(ROOT / ".tools" / "arduino-cli.yaml"))
    parser.add_argument(
        "--with-trained-models",
        action="store_true",
        help="Copy ml/generated/{model.c,fft_model.c} into the staged sketch instead of stubs.",
    )
    parser.add_argument(
        "--export-sketch",
        type=Path,
        help="Write the staged sketch files (excluding config.local.h*) to this directory.",
    )
    parser.add_argument(
        "--skip-compile",
        action="store_true",
        help="Only stage/export the sketch (requires --export-sketch).",
    )
    args = parser.parse_args()
    if args.skip_compile and not args.export_sketch:
        raise SystemExit("--skip-compile requires --export-sketch.")
    if not args.skip_compile and not Path(args.cli).is_file() and shutil.which(args.cli) is None:
        raise SystemExit("Arduino CLI is required; install the esp32 board core, PubSubClient, and ArduinoJson.")

    def run_build(sketch: Path):
        command = [args.cli]
        if Path(args.config).is_file():
            command += ["--config-file", args.config]
        command += [
            "compile",
            "--fqbn",
            "esp32:esp32:esp32",
            "--warnings",
            "all",
            "--build-path",
            str(ROOT / ".tools" / "arduino-build"),
            "--output-dir",
            str(ROOT / "artifacts" / "firmware"),
            str(sketch),
        ]
        subprocess.run(command, check=True)

    if args.export_sketch:
        try:
            sketch = stage_sketch(args.export_sketch, with_trained_models=args.with_trained_models)
        except ValueError as exc:
            raise SystemExit(str(exc))
        if not args.skip_compile:
            run_build(sketch)
        return

    with tempfile.TemporaryDirectory(prefix="ce339-build-") as directory:
        sketch = stage_sketch(Path(directory) / "sketch", with_trained_models=args.with_trained_models)
        run_build(sketch)


if __name__ == "__main__":
    main()
