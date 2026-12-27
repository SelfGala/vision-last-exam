"""Cross-check the two independent records and test sensitivity.

Supply the extracted P11_P12 directory as an optional argument for a complete
pixel comparison. No source files are needed for the normal local checks.
"""
import csv
import hashlib
import json
from pathlib import Path
import sys

import cv2 as cv
import numpy as np

TASK = Path(__file__).resolve().parents[1]
ASSETS = TASK / "environment/assets"
sys.path.insert(0, str(TASK / "solution"))
from solver import solve


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_json(path):
    return json.loads(path.read_text(encoding="utf8"))


def process(frame, left):
    x = 585 if left else 1058
    g = np.uint8(frame[185:415, x:x + 178].mean(axis=-1))
    dark = cv.GaussianBlur((g < 61).astype("float32"), (23, 23), 5.0)
    w = np.clip((dark - 0.27) * 4, 0, 1)
    masked = np.uint8(np.clip(w * g + (1 - w) * 156, 0, 255))[:154]
    smoothed = cv.GaussianBlur(masked.astype("float32"), (0, 0), 3.0)
    return np.uint8(np.clip(np.round(smoothed / 8) * 8, 0, 255))


def check_pixels(base, key, row):
    path = base / "Kinect_1" / row["source"]
    assert digest(path) == row["sha256"]
    marks = base / "OptiTrack_Global_Frame" / (path.stem + ".csv")
    with marks.open(encoding="utf8", newline="") as f:
        csv_rows = list(csv.reader(f))[1:]
    both = [i for i, r in enumerate(csv_rows) if r[1:3] == ["transfer", "transfer"]]
    start = round((both[0] + both[-1]) / 8) - 4
    assert start == row["first"]
    assert [(both[0] + 3) // 4, both[-1] // 4] == row["transfer"]
    raw = cv.VideoCapture(str(path))
    released = cv.VideoCapture(str(ASSETS / (key + ".avi")))
    for _ in range(start):
        assert raw.grab()
    for _ in range(9):
        ok, frame = raw.read()
        valid, crop = released.read()
        assert ok and valid
        original = process(frame, key.startswith("Give"))
        assert np.array_equal(original, crop[:, :, 0]), key
    assert not released.grab()
    raw.release()
    released.release()


def check():
    folder = TASK / "authoring"
    for name, sha in read_json(folder / "inputs.json").items():
        assert digest((TASK if name == "instruction.md" else ASSETS) / name) == sha
    source = read_json(folder / "source.json")
    expected = read_json(TASK / "tests/gt.json")
    assert len(source) == 12 and len(expected) == 6
    assert len({v["sha256"] for v in source.values()}) == 6
    for give, take in expected.items():
        assert source[give] == source[take]
        assert give.startswith("Give") and take.startswith("Take")
    if len(sys.argv) == 2:
        for key, row in source.items():
            check_pixels(Path(sys.argv[1]), key, row)
        print("All 108 released frames match the source crops.")
    for width, top in ((27, 100), (23, 100), (31, 100), (27, 95), (27, 105)):
        assert solve(ASSETS, width, top) == expected
    blind = read_json(folder / "blind.json")
    assert sorted(blind.values()) == sorted(expected.values())
    assert sorted(k for k, v in expected.items() if blind[k] != v) == ["Give03", "Give06"]
    print("Source pairs verified. Five visual checks agree. Blind trial scored 4/6 pairs.")


if __name__ == "__main__":
    check()
