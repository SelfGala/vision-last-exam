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

import compute

title("SLOSHING   /   SIMULTANEOUS STRIPS", "The closest alternative exchanges two motion logs")
*ids, images, tracks = compute.load(assets)
x = compute.measure(images)
cost = compute.costs(x, compute.predict(tracks))
mids = [ids[2].index(k) for k in ["M01","M08"]]
assert np.array_equal(tracks[mids[0]][:,:3], tracks[mids[1]][:,:3])
text(46, 166, "Frame number", .62, muted)
for i,t in enumerate([1,5,10,17,21,23]):
    text(208+101*i,166,t,.62,ink,2)
for i,(left,right) in enumerate([("L01","R01"),("L09","R15")]):
    y = 190+209*i
    a, b = ids[0].index(left), ids[1].index(right)
    text(47,y+67,left,.74,teal,2)
    text(102,y+67,right,.74,orange,2)
    for j,t in enumerate([1,5,10,17,21,23]):
        xx = 187+101*j
        picture(xx,y,images[0,a,t-1],1.4)
        picture(xx+44,y,images[1,b,t-1],1.4)
        line(xx,y+134,xx+86,y+134, (209, 249, 250),1)
    text(840,y+15,"Fit cost for each command",.63,muted)
    for m,idx in enumerate(mids):
        chosen = labels[left] == ids[2][idx]
        text(840,y+63+42*m,ids[2][idx],.74,ink)
        text(951,y+63+42*m,f"{cost[a,b,idx]:.5f}",.74,teal if chosen else muted,2 if chosen else 1)
        if chosen:
            text(1102,y+63+42*m,"recorded",.60,teal,2)
line(45,610,1313,610)
text(46,650,"M01 and M08 share both horizontal accelerations. Only the vertical command differs.",.71,ink,2)
text(46,695,"Both pairs prefer M08 in isolation. Using each command once puts M08 with L01 and R01.",.68,muted)
text(46,731,"The horizontal marks indicate the resting level. Lower fit costs are better.",.66,muted)
assert cv.imwrite(str(here/"evidence.png"),page)
