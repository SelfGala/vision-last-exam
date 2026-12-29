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

fields = json.loads((here/"source.json").read_text(encoding="utf-8"))["fields"]
title("CUTTER 079   /   THREE SUCCESSIVE SLOTS", "Two neighbours share no rows. A third view overlaps both.")
# Preserve the camera's vertical coordinate. The horizontal spacing separates the views.
top = 244
step = 1.92
row0 = fields["Q093"]["raw_y"]
for raw_y in [288,604,736,1052,1184]:
    y = top+round(step*(raw_y-row0)/4)
    line(114,y,1104,y)
    text(42,y+5,raw_y,.55,muted)
text(40,216,"row",.53,muted)
for x,key in [(158,"Q093"),(494,"Q105"),(830,"Q205")]:
    item = fields[key]
    slot = round(item["angle"]*399/360)
    text(x,167,key,.78,ink,2)
    text(x,203,"slot "+str(slot)+"   "+format(item["angle"],".2f")+" deg",.62,muted)
    img = cv.imread(str(assets/"views"/(key+".png")))
    y = top+round(step*(item["raw_y"]-row0)/4)
    picture(x,y,img,step)
for y0,y1,caption in [(604,736,"132 rows"),(736,1052,"316 rows")]:
    y = top+round(step*(y0-row0)/4)
    yy = top+round(step*(y1-row0)/4)
    line(1145,y,1145,yy,teal,2)
    line(1136,y,1154,y,teal,2)
    line(1136,yy,1154,yy,teal,2)
    text(1167,(y+yy)//2+4,caption,.58,teal,2)
line(45,702,1313,702)
text(45,738,"Images placed at source heights. Brackets give the overlap with Q105 in original camera rows.",.65,muted)
assert cv.imwrite(str(here/"evidence.png"),page)
