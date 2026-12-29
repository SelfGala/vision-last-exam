"""Render the reviewer figure from the released inputs and the independent source labels."""
from pathlib import Path
import json
import sys

import cv2 as cv
import numpy as np

here = Path(__file__).resolve().parent
assets = here.parent / "environment" / "assets"
sys.path.insert(0, str(here.parent / "solution"))
labels = json.loads((here.parent / "tests" / "gt.json").read_text(encoding="utf-8"))
ink, muted, rule = (58, 41, 21), (111, 93, 71), (231, 224, 212)
teal, orange = (116, 114, 0), (36, 84, 191)
page = np.full((760, 1360, 3), 255, np.uint8)


def text(x, y, label, size=.65, colour=ink, weight=1):
    cv.putText(page, str(label), (x, y), cv.FONT_HERSHEY_SIMPLEX, size, colour, weight, cv.LINE_AA)


def line(x, y, u, v, colour=rule, width=1):
    cv.line(page, (x,y), (u,v), colour, width, cv.LINE_AA)


def picture(x, y, image, scale):
    img = cv.resize(image, None, fx=scale, fy=scale, interpolation=cv.INTER_NEAREST)
    page[y:y+img.shape[0], x:x+img.shape[1]] = img


def title(domain, header):
    text(45, 44, domain, .63, teal, 2)
    text(44, 97, header, 1.05, ink, 2)
    line(45, 121, 1313, 121, rule, 2)

import solver

title("PRESSURE PLATE   /   20 ms PER FRAME", "The two right feet the blind answer exchanged")
text(46, 160, "Trial A, peak contact", .73, ink, 2)
text(530, 160, "Mean of the two load curves", .73, ink, 2)
for col, (s, color) in enumerate([("L", teal), ("R", orange)]):
    contacts, curves = solver.observations(assets, s)
    for row, lk in enumerate(["L22", "L55"]):
        rk = labels[lk]
        key = lk if s == "L" else rk
        idx = int(key[1:])-1
        x = 50 + 210*col
        y = 210 + row*245
        text(x+36, y-12, key, .72, color, 2)
        mask = contacts[2*idx]
        gray = np.uint8(np.rint(255*(mask/255)**.4))
        field = cv.applyColorMap(gray, cv.COLORMAP_INFERNO)
        picture(x, y, cv.resize(field, (140,205),interpolation=cv.INTER_NEAREST),1)
        if col == 0:
            for gy, tick in [(y+15, "1"), (y+103, ".5"), (y+191, "0")]:
                line(539, gy, 1295, gy)
                text(493,gy+6,tick,.55,muted)
            for j in range(5):
                xx = 539+j*172
                line(xx,y+15,xx,y+191)
                text(xx-8,y+213,j*200,.53,muted)
            text(1271,y+213,"ms",.50,muted)
        load = curves[idx].mean(0)
        xs = np.rint(539+(10+20*np.arange(len(load)))*.86)
        points = np.column_stack([xs, y+191-np.rint(176*load)]).astype(np.int32)
        cv.polylines(page, [points], False, color, 3, cv.LINE_AA)
line(45, 695, 1313, 695)
text(45, 732, "Right prints mirrored. Each trace uses its own peak load. Rows show the recorded pairs.", .68, muted)
assert cv.imwrite(str(here/"evidence.png"), page)

# Show the failure of the spatial control independently of the model's prediction.
report = json.loads((here / "diagnostic.json").read_text(encoding="utf-8"))["reference"]
rows = report["shape_only_changes"]
curves = {s: solver.observations(assets, s)[1].mean(1) for s in "LR"}
page.fill(255)
title("PRESSURE PLATE   /   THE FOUR DISPLACED PARTNERS", "Why the better template match loses on timing")
for j, caption in enumerate(["Spatial assignment", "Recorded pairing"]):
    x = 48 + j*655
    text(x, 161, caption, .79, ink, 2)
    k = j + 1
    for i, row in enumerate(rows):
        y = 188 + i*115
        for frac in [0, .5, 1]:
            line(x+90,y+int(92*frac),x+605,y+int(92*frac))
        for name, colour, pos in [(row[0], teal, 33), (row[k], orange, 73)]:
            text(x, y+pos, name, .72, colour, 2)
            values = curves[name[0]][int(name[1:])-1]
            px = x + 90 + np.rint((np.arange(44)+.5)*515/44)
            pts = np.column_stack([px, y+92-np.rint(92*values)]).astype(np.int32)
            cv.polylines(page, [pts], False, colour, 3, cv.LINE_AA)
    for t in range(0, 801, 200):
        text(x+86+round(t*515/880), 658, t, .5, muted)
    text(x+604, 658, "ms", .5, muted)
    scores = report["shape_vs_recorded"]
    label = "Spatial cost %.3f    Load cost %.3f" % (scores["geometry"][j], scores["load"][j])
    text(x, 713, label, .72, ink, 2)
assert cv.imwrite(str(here / "cycle.png"),page)
