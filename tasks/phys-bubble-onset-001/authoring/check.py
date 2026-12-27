"""Verify the hidden event, released pixels and robustness. Optional argument is V7.avi."""
from pathlib import Path
import hashlib
import json
import sys

import cv2 as cv
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
ASSETS = ROOT / "environment/assets"
sys.path.insert(0, str(ROOT / "solution"))
from solver import solve


def read(p):
    return json.loads(p.read_text(encoding="utf8"))


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def verify_source(path, source):
    assert digest(path) == source["sha"]
    cap = cv.VideoCapture(str(path))
    raw = []
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        raw.append(frame[:, :, 0])
    cap.release()
    before, begin = source["anchor"], source["begin"]
    assert len(raw) == 398
    for name, n in [("before", before)] + [(f"Rim{i}", begin + i) for i in range(8)]:
        assert np.array_equal(raw[n], cv.imread(str(ASSETS / (name + ".png")), -1))

    def measure(level, count):
        for n in range(before + 1, begin):
            difference = raw[n][386:].astype(np.int16) - raw[n - 1][386:]
            row, col = np.where(difference > level)
            if len(col) >= count:
                return dict(frame=n, x=float(np.median(col)), y=float(np.median(row) + 386),
                            n=len(col))
        raise AssertionError("No onset")
    assert measure(35, 20) == source["selected"]
    for level, record in source["thresholds"].items():
        assert record == measure(int(level), 15)
    print("All nine images and the held-out event match the original.")


def main():
    source = read(HERE / "source.json")
    if len(sys.argv) == 2:
        verify_source(Path(sys.argv[1]), source)
    for name, sha in read(HERE / "inputs.json").items():
        assert digest((ROOT if name == "instruction.md" else ASSETS) / name) == sha
    event = source["selected"]
    for m in source["thresholds"].values():
        assert (event["x"], event["frame"]) == (m["x"], m["frame"])
    key = read(ROOT / "tests/gt.json")
    assert key == dict(x=int(event["x"]), age=source["begin"] - event["frame"])
    blind = read(HERE / "blind.json")
    assert abs(blind["x"] - key["x"]) == 28 and abs(blind["age"] - key["age"]) == 1
    answers = [solve(ASSETS, level, half_width)
               for level in (149, 153, 157, 161, 165) for half_width in (88, 100, 112)]
    for pred in answers:
        assert abs(pred["x"] - key["x"]) <= 5 and abs(pred["age"] - key["age"]) <= 1
    print("All 15 settings passed. Distinct estimates",
          sorted(set((p["x"], p["age"]) for p in answers)))


if __name__ == "__main__":
    main()
