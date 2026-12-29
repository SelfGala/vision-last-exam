"""Make a review plate from native-resolution crops and the three saved comparisons."""
import json
from pathlib import Path
import sys

import cv2 as cv
import numpy as np

HERE = Path(__file__).resolve().parent
ASSETS = HERE.parent / "environment" / "assets"
INK, ACCENT, MUTED = (43, 37, 23), (105, 101, 0), (97, 88, 74)


def label(canvas, text, pos, size=.6, color=INK, width=1):
    cv.putText(canvas, text, pos, cv.FONT_HERSHEY_SIMPLEX, size, color, width, cv.LINE_AA)


def load(name):
    return json.loads((HERE / name).read_text())


def photo(key):
    x = {"A_start": 285, "A11": 285, "A17": 285, "B_start": 316, "B02": 328, "B01": 422,
         "C_start": 332, "C03": 332, "A06": 285}[key]
    source = cv.imread(str(ASSETS / key[0] / (key + ".jpg")))
    if key[0] == "C":
        source = cv.convertScaleAbs(source, alpha=3.)
    y = 84 if key[0] == "B" else 18
    return source[y:y+280, x-140:x+140]


def figure():
    replay = load("initialization.json")
    motion = load("timing.json")["B02"]
    blind = replay["visual_blend"]["errors_deg"]
    chart = load("diagnostic.json")["errors_deg"]["C03"]
    rows = [
        ("A", "Choosing a longitude over the Pacific", ("A_start", "A11", "A17"),
         "A11   /   solver replay", [
             ("All angles start at zero", replay["flat_blend"]["errors_deg"]["A11"]),
             ("Read the map first", replay["visual_blend"]["errors_deg"]["A11"])]),
        ("B", "Separating spin from stand rotation", ("B_start", "B02", "B01"),
         "B02   /   stand motion", [
             ("Stand held fixed", motion["fixed_base_error_deg"]),
             ("High, sticker and map", blind["B02"])]),
        ("C", "Registering a dim view against a bright map", ("C_start", "C03", "A06"),
         "C03   /   photo reconstruction", [
             ("Fit C on its own", chart["graph"]),
             ("Use A as the map", chart["joint"])])]
    canvas = np.full((3*410+15, 1248, 3), (249, 250, 250), np.uint8)
    for row, (take, title, keys, header, values) in enumerate(rows):
        y = 410*row
        cv.rectangle(canvas, (24, y+21), (61, y+56), ACCENT, -1)
        label(canvas, take, (35, y+46), .68, (255, 255, 255), 2)
        label(canvas, title, (78, y+47), .85, INK, 2)
        for j, k in enumerate(keys):
            left = 24 + 292*j
            canvas[y+74:y+354, left:left+280] = photo(k)
            label(canvas, k + ("   (3x gain)" if k[0] == "C" else ""), (left+2, y+382), .63, MUTED)
        x = 922
        label(canvas, header, (x, y+103), .58, INK, 2)
        label(canvas, "Direction error", (x, y+132), .53, MUTED)
        for j, (title, value) in enumerate(values):
            top = y + 174 + j*103
            label(canvas, title, (x, top), .61, MUTED)
            label(canvas, f"{value:.2f} deg", (x, top+42), 1., ACCENT if j else INK, 2)
        if row < 2:
            cv.line(canvas, (24, y+404), (1220, y+404), (223, 219, 209), 1)
    return canvas


if __name__ == "__main__":
    assert cv.imwrite(sys.argv[1], figure(), [cv.IMWRITE_JPEG_QUALITY, 95])
