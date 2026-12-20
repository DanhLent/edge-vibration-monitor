"""Prepare a private ESP32 raw replay and check both 1 Hz-bin bands against NumPy."""
import argparse
import csv
import hashlib
from io import TextIOWrapper
import json
from pathlib import Path
import re
import shutil
from zipfile import ZipFile

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
RAW = "starter/data/pump_raw_60s.csv"
N = 1000


def prepare(archive, sketch):
    with ZipFile(archive) as source:
        raw_bytes = source.read(RAW)
        with source.open(RAW) as data:
            rows = list(csv.DictReader(TextIOWrapper(data, encoding="utf-8")))
    if len(rows) != 60 * N or any(int(row["n"]) != i for i, row in enumerate(rows)):
        raise ValueError("Expected 60 continuous windows")
    frames = np.array([int(row["ax"]) for row in rows], dtype=np.int16).reshape(-1, N)
    data = frames.astype(np.float64)/8192
    spectrum = np.fft.rfft(data-data.mean(axis=1, keepdims=True))
    power = 2 * abs(spectrum)**2 / N**2
    expected = np.column_stack((power[:,20:31].sum(axis=1),power[:,45:56].sum(axis=1)))
    sketch.mkdir(parents=True)
    for name in ("fft.h", "fft.cpp"):
        shutil.copyfile(ROOT/"firmware"/name, sketch/name)
    shutil.copyfile(Path(__file__).with_name("replay.ino"), sketch/(sketch.name+".ino"))
    with (sketch/"frames.h").open("w") as stream:
        stream.write("static const int16_t frames[][FFT_SAMPLES] = {\n")
        for frame in frames:
            stream.write("{\n")
            for start in range(0,N,25):
                stream.write(", ".join(map(str,frame[start:start+25]))+",\n")
            stream.write("},\n")
        stream.write("};\n")
    (sketch/"reference.json").write_text(json.dumps({
        "source_sha256":hashlib.sha256(raw_bytes).hexdigest(), "expected":expected.tolist()
    }))


def verify(sketch, serial, output):
    reference = json.loads((sketch/"reference.json").read_text())
    pattern = r"^E2_REPLAY,(\d+),([\d.eE+-]+),([\d.eE+-]+),(\d+)\s*$"
    observed = re.findall(pattern, serial.read_text(errors="replace"), re.M)
    expected = np.array(reference.pop("expected"))
    if [int(row[0]) for row in observed] != list(range(len(expected))):
        raise ValueError("Incomplete ESP32 replay")
    actual = np.array([[float(row[1]),float(row[2])] for row in observed])
    elapsed = [int(row[3]) for row in observed]
    deviation = abs(actual-expected)
    relative = deviation/expected
    if not np.allclose(actual, expected, rtol=.001, atol=1e-10):
        raise ValueError("ESP32 replay missed the TH5 feature tolerance")
    reference.update(windows=len(expected), values=expected.size, max_absolute_error=float(deviation.max()),
                     max_relative_error=float(relative.max()), tolerance_relative=.001,
                     vectors_sha256=hashlib.sha256((sketch/"frames.h").read_bytes()).hexdigest(),
                     fft_cpp_sha256=hashlib.sha256((sketch/"fft.cpp").read_bytes()).hexdigest(),
                     first_us=elapsed[0], warm_us_median=float(np.median(elapsed[1:])))
    output.write_text(json.dumps(reference,indent=2)+"\n")
    print(json.dumps(reference))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="operation", required=True)
    make = sub.add_parser("prepare")
    make.add_argument("archive", type=Path)
    make.add_argument("sketch", type=Path)
    check = sub.add_parser("verify")
    check.add_argument("sketch", type=Path)
    check.add_argument("serial", type=Path)
    check.add_argument("output", type=Path)
    args = parser.parse_args()
    if not args.sketch.resolve().is_relative_to(ROOT/"artifacts"):
        parser.error("The private replay sketch must stay under ignored artifacts")
    if args.operation == "prepare":
        prepare(args.archive, args.sketch)
    else:
        verify(args.sketch, args.serial, args.output)


if __name__ == "__main__":
    main()
