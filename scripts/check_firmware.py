"""Compile or export the Wokwi ESP32 sketch without modifying tracked source files."""
import argparse
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
TRAINED_MODELS = ("model.c", "fft_model.c")


def stage_sketch(destination: Path, *, with_trained_models: bool) -> Path:
    if destination.exists():
        shutil.rmtree(destination)
    shutil.copytree(
        ROOT / "firmware",
        destination,
        ignore=shutil.ignore_patterns("config.local.h.example", "config.local.h"),
    )
    if with_trained_models:
        for name in TRAINED_MODELS:
            shutil.copy2(ROOT / "ml" / "generated" / name, destination / name)
    return destination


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
        sketch = stage_sketch(args.export_sketch, with_trained_models=args.with_trained_models)
        if not args.skip_compile:
            run_build(sketch)
        return

    with tempfile.TemporaryDirectory(prefix="ce339-build-") as directory:
        sketch = stage_sketch(Path(directory) / "sketch", with_trained_models=args.with_trained_models)
        run_build(sketch)


if __name__ == "__main__":
    main()
