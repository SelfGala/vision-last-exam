"""Show three camera-frame components over time and a photograph from each take."""
from pathlib import Path
import json
import sys

import cv2 as cv
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "environment" / "assets"


def label(image, message, x, y, size=.52, colour=(68, 62, 33), width=1):
    cv.putText(image, message, (x, y), cv.FONT_HERSHEY_SIMPLEX, size, colour, width, cv.LINE_AA)


def plot():
    gold = json.loads((ROOT / "tests" / "gt.json").read_text())
    raw = json.loads((ROOT / "authoring" / "recovered.json").read_text())
    target = (136, 116, 8)
    other = (54, 74, 208)
    blocks = []
    for take, frame in zip("ABC", [72, 90, 42]):
        ids = sorted(k for k in gold if k.startswith(take))
        left = cv.imread(str(ASSETS / take / f"{frame:03}.jpg"))
        if take == "C":
            left = cv.convertScaleAbs(left, alpha=3.)
        left = cv.resize(left, (480, 279), interpolation=cv.INTER_AREA)
        row = np.full((348, 1170, 3), 249, np.uint8)
        row[47:326, 18:498] = left
        label(row, f"{take}{frame:03}" + ("   (3x gain)" if take == "C" else ""), 19, 31, .66,
              width=2)
        expected, recovered = (np.array([m[k] for k in ids]) for m in (gold, raw))
        errors = np.degrees(np.arccos(np.clip((expected*recovered).sum(axis=1), -1, 1)))
        label(row, f"Max {max(errors):.2f} deg    RMS {np.mean(errors**2)**.5:.2f} deg",
              822, 31, .50)
        label(row, "Sensor", 542, 31, .53, target, 2)
        label(row, "Image", 654, 31, .53, other, 2)
        xs = np.linspace(570, 1125, len(ids)).round().astype(int)
        for k, component in enumerate("xyz"):
            centre = 89 + 86*k
            label(row, component, 532, centre+5, .65, width=2)
            for line in [-1, 0, 1]:
                y = centre-line*34
                cv.line(row, (565, y), (1130, y), (215, 215, 215), 1)
                label(row, str(line), 1134, y+4, .38)
            curve = np.c_[xs, np.rint(centre-34*expected[:, k]).astype(int)]
            cv.polylines(row, [curve], False, target, 2, cv.LINE_AA)
            for x, v in zip(xs, recovered[:, k]):
                cv.circle(row, (x, round(centre-34*v)), 4, other, 2, cv.LINE_AA)
        for n in range(0, len(ids), 4):
            label(row, ids[n], xs[n]-14, 326, .4)
        blocks.append(row)
    return np.vstack(blocks)


if __name__ == "__main__":
    assert cv.imwrite(sys.argv[1], plot())
