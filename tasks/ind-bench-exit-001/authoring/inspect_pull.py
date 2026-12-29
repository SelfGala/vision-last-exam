"""Reviewer overlay of oriented parts and their nominal swept paths."""
import json
import sys
from pathlib import Path

import cv2 as cv
import numpy as np

T = Path(__file__).resolve().parents[1]
A = T / "environment" / "assets"


def load(p):
    return json.loads(p.read_text(encoding="utf-8"))


def render(key):
    board = load(A / "board.json")
    poses = load(T / "solution" / "records.json")
    tray, target, end = board["moves"][key]
    hits = load(T / "tests" / "gt.json")[key]
    im = cv.imread(str(A / "trays" / (tray + ".jpg")))

    def pix(p):
        return tuple(np.rint(p/1.5 - .5).astype(int))

    marks = []
    for item, (x, y, phi, family) in poses[tray].items():
        l, w = board["gauges"][family]
        u = np.array([np.cos(phi), -np.sin(phi)])
        a = np.array([x, y])
        d = (l-w)/2
        if item == target:
            sign = 1 if end == "tip" else -1
            first = a - sign*u*d
            layer = im.copy()
            cv.line(layer, pix(first), pix(first+sign*3000*u), (99, 232, 255), round(w/1.5), cv.LINE_AA)
            im = cv.addWeighted(layer, .45, im, .55, 0)
        color = (40, 223, 255) if item == target else (57, 62, 252) if item in hits else (207, 240, 75)
        if d:
            cv.arrowedLine(im, pix(a-d*u), pix(a+d*u), color, 2, cv.LINE_AA, tipLength=.09)
        else:
            cv.circle(im, pix(a), round(w/3), color, 2, cv.LINE_AA)
        marks.append((pix(a), item, color))
    for p, item, color in marks:
        for col, size in [((17, 17, 23), 4), (color, 1)]:
            cv.putText(im, item, p, 0, .54, col, size, cv.LINE_AA)
    cv.putText(im, f"{key}   {tray}   {target}   {end}", (15, 36), 0, .85, (25, 22, 35), 2, cv.LINE_AA)
    return im


if __name__ == "__main__":
    assert cv.imwrite(sys.argv[2], render(sys.argv[1]))
