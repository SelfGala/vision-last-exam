"""Rebuild every labelled input from the source archive specified in the README."""
import hashlib
import json
import sys
import zipfile
from pathlib import Path

import cv2 as cv
import numpy as np

root = Path(__file__).resolve().parents[1]
assets = root / "environment" / "assets"
source = json.loads((root / "authoring" / "source.json").read_text(encoding="utf-8"))
gold = json.loads((root / "tests" / "gt.json").read_text(encoding="utf-8"))
original = Path(sys.argv[1])
cv.setNumThreads(1)


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()

import struct


def render(data):
    h, w, nt = struct.unpack_from("<3h", data, 42)
    assert struct.unpack_from("<2h", data, 70) == (64,64)
    samples = np.frombuffer(data, "<f8", offset=352).reshape(nt,w,h).transpose(0,2,1)
    cells = np.zeros((440,44,32), np.float32)
    row, col = (44-h)//2, (32-w)//2
    cells[:nt,row:row+h,col:col+w] = np.maximum(samples[:,::-1,::-1],0)
    means = cells.reshape(44,10,44,32).mean(1)
    image = np.rint(255*means/means.max()).astype(np.uint8)
    sheet = image.reshape(4,11,44,32).transpose(0,2,1,3).reshape(176,352)
    return np.repeat(np.repeat(sheet,3,0),2,1)


with zipfile.ZipFile(original) as archive:
    parent = {}
    for name, entry in source.items():
        foot, trial = name.split(".")[0].split("_")
        folder, person, filename = entry["path"].split("/")
        side = "left" if foot[0]=="L" else "right"
        number = {"A":1, "B":24}[trial]
        assert folder == "HealthyControls" and filename == f"{side}_foot_trial_{number:02}.nii"
        assert parent.setdefault(foot, person) == person
        data = archive.read(entry["path"])
        assert hashlib.sha256(data).hexdigest() == entry["sha256"]
        assert np.array_equal(render(data), cv.imread(str(assets / name), cv.IMREAD_UNCHANGED))
assert len(source)==220 and len(parent)==110
assert {p for p in parent.values()} == {f"C{i:02}" for i in range(1,56)}
left, right = [{v:k for k,v in parent.items() if k.startswith(s)} for s in "LR"]
assert len(left)==len(right)==55
assert {left[p]:right[p] for p in left} == gold
print("55 parent records, 220 source trials, 9,680 pressure frames and all pair labels verified.")
