"""Prepare and verify a private Arduino parity sketch using the generated TH5 model."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import re
import shutil

ROOT = Path(__file__).resolve().parents[1]
SCRATCH = ROOT / "artifacts/ml"


def prepare(result_dir, sketch, simulator=False, fft=False):
    sketch.mkdir(parents=True, exist_ok=True)
    prefix = "fft_" if fft else ""
    source = prefix + "model.c"
    shutil.copyfile(result_dir / source, sketch / source)
    if fft:
        (sketch / "fft_model.h").write_text('#pragma once\n#include "model.h"\n'
                                             '#ifdef __cplusplus\nextern "C" {\n#endif\n'
                                            'bool fft_model_is_ready(void);\n'
                                            'int8_t fft_model_predict(float, float, float, float);\n'
                                            '#ifdef __cplusplus\n}\n#endif\n')
    shutil.copyfile(ROOT / "firmware/model.h", sketch / "model.h")
    partition = "simulator" if simulator else ("temporal" if fft else "host")
    with (result_dir / partition / "parity.csv").open() as stream:
        cases = list(csv.DictReader(stream))
    fields = ("rms", "peak", "p1x", "p2x") if fft else ("rms", "peak")
    members = ", ".join(fields)
    call = ", ".join(f"entry.{field}" for field in fields)
    vectors = [f"struct Case {{ float {members}; int8_t expected; }};", "constexpr Case cases[] = {"]
    for case in cases:
        values = ", ".join(float(case[key]).hex()+"f" for key in fields)
        vectors.append(f'  {{ {values}, {case["expected_python_class"]} }},')
    vectors.append("};")
    (sketch / "cases.h").write_text("\n".join(vectors) + "\n")
    (sketch / f"{sketch.name}.ino").write_text("""#include "MODEL_HEADER"
#include "cases.h"

void setup() {
  Serial.begin(115200);
  unsigned correct = 0;
  for (const auto& entry : cases) {
    if (MODEL_PREDICT(MODEL_ARGS) == entry.expected) ++correct;
  }
  constexpr unsigned count = sizeof cases / sizeof cases[0];
  Serial.printf("E2_PARITY,%u,%u,%u\\n", count, correct, MODEL_READY());
}
void loop() { delay(1000); }
""".replace("MODEL_HEADER", prefix+"model.h").replace("MODEL_PREDICT", prefix+"model_predict")
       .replace("MODEL_ARGS", call).replace("MODEL_READY", prefix+"model_is_ready"))
    results = json.loads((result_dir / partition / "parity.json").read_text())
    (sketch / "manifest.json").write_text(json.dumps({
        "vector_count": len(cases), "boundary_vector_count": results["boundary_vector_count"],
        "vectors_sha256": hashlib.sha256((sketch / "cases.h").read_bytes()).hexdigest(),
        "export_sha256": hashlib.sha256((sketch / source).read_bytes()).hexdigest(),
    }, indent=2) + "\n")


def verify(sketch, serial_log, output):
    manifest = json.loads((sketch / "manifest.json").read_text())
    pattern = r"^E2_PARITY,(\d+),(\d+),1\s*$"
    results = re.findall(pattern, serial_log.read_text(errors="replace"), re.MULTILINE)
    expected = str(manifest["vector_count"])
    if not results or any(result != (expected, expected) for result in results):
        raise ValueError("ESP32 serial did not report complete agreement on all prepared vectors")
    manifest.update(agreement_count=int(expected), serial_sha256=hashlib.sha256(serial_log.read_bytes()).hexdigest())
    output.write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"ESP32 agreement {expected}/{expected}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    build = sub.add_parser("prepare")
    build.add_argument("result_dir", type=Path)
    build.add_argument("sketch", type=Path)
    build.add_argument("--simulator", action="store_true", help="Use independent probes without official rows")
    build.add_argument("--fft", action="store_true")
    check = sub.add_parser("verify")
    check.add_argument("sketch", type=Path)
    check.add_argument("serial_log", type=Path)
    check.add_argument("output", type=Path)
    args = parser.parse_args()
    if not args.sketch.resolve().is_relative_to(SCRATCH):
        parser.error("Private vectors must stay under artifacts/ml")
    if args.action == "prepare":
        prepare(args.result_dir, args.sketch, args.simulator, args.fft)
    else:
        verify(args.sketch, args.serial_log, args.output)


if __name__ == "__main__":
    main()
