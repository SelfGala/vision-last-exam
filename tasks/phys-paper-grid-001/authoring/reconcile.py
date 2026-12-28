"""Reconcile source measurements with the task. See README for the input path."""
import hashlib
import json
import sys
from pathlib import Path

import cv2 as cv
import numpy as np

here = Path(__file__).resolve().parent
src = json.loads((here/"source.json").read_text(encoding="utf-8"))
assets = here.parent/"environment"/"assets"
recorded = json.loads((here.parent/"tests"/"gt.json").read_text(encoding="utf-8"))
raw = Path(sys.argv[1])
cv.setNumThreads(1)


def sha(path):
    with path.open("rb") as handle:
        digest = hashlib.sha256()
        for part in iter(lambda: handle.read(1048576), b""):
            digest.update(part)
        return digest.hexdigest()


def check():
    truth = {}
    for tag, row in src["inputs"].items():
        frame = row["frame"]
        stem = f"frame{frame:06d}_cam"
        xyz = raw/"coordinates"/"3d"/(stem+"001.txt")
        uv = raw/"images"/"uv_view"/(stem+"006.jpg")
        assert sha(xyz)==row["XYZ"] and sha(uv)==row["UV"]
        for name, camera in (("A",1),("B",3)):
            photo = raw/"images"/"normal_view"/(stem+f"{camera:03d}.jpg")
            assert sha(photo)==row[name]
        data = np.loadtxt(xyz,delimiter=",").reshape(13,15,3)
        if tag=="reference":
            reference = json.loads((assets/"calibration.json").read_text(encoding="utf-8"))
            assert data.round(6).tolist() == reference["reference_xyz"]
            continue
        for i in (3,6,9):
            for j in (3,7,11):
                truth[f"{tag}_r{i}_c{j}"] = data[i,j].round(6).tolist()
    assert truth == recorded
    print("20 pairs of cameras, the calibration pose, their UV images and 180 measured 3D points agree.")


if __name__ == "__main__":
    check()
