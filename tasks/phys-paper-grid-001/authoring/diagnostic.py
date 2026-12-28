"""Reproduce the reviewer control on the distributed inputs.

Run with python authoring/diagnostic.py. Results are printed as JSON.
"""
from pathlib import Path
import json
import sys
import itertools

import cv2 as cv
import numpy as np
from scipy.optimize import linear_sum_assignment
from scipy.spatial.distance import cdist

base = Path(__file__).resolve().parents[1]
assets = base / "environment" / "assets"
sys.path.insert(0, str(base / "solution"))
import compute


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


gold = read(base / "tests" / "gt.json")
cv.setNumThreads(1)


def metrics(errors):
    e = np.array(errors)
    i = np.unravel_index(e.argmax(),e.shape)
    return {"within":int((e<=5).sum()), "maximum_mm":float(e.max()),
            "rms_mm":float(np.sqrt(np.mean(e**2))),
            "worst":f"Q{i[0]+1:02d}_r{3+3*i[1]}_c{3+4*i[2]}"}


def report():
    config = read(assets/"calibration.json")
    cameras = list(map(np.array,config["projection_matrices"].values()))
    ref = np.array(config["reference_xyz"])
    corners = np.array([[0,0],[14,0],[14,12],[0,12]],"f")
    y, x = np.indices((13,15))
    grid = np.stack((x,y),2).astype("f")
    def projected(view):
        pts = np.array([edge[0] for edge in view],"f")
        h = cv.getPerspectiveTransform(corners,pts)
        return cv.perspectiveTransform(grid,h).reshape(-1,2).astype(float)
    errors = {"planar":[], "border_interpolation":[], "surface":[]}
    for n in range(1,21):
        tag = f"Q{n:02d}"
        detected = compute.read_pair(assets,tag)
        borders = [[e+1 for e in side] for side in detected]
        flat = compute.tril(cameras,[projected(view) for view in borders]).reshape(13,15,3)
        rim = compute.frame(borders,cameras,ref)
        approx = compute.coons(rim)
        fit = compute.geometry(detected,cameras,ref)
        truth = np.array([[gold[f"{tag}_r{r}_c{c}"] for c in (3,7,11)] for r in (3,6,9)])
        for key, value in zip(errors,[flat,approx,fit]):
            errors[key].append(np.linalg.norm(value[3:10:3,3:12:4]-truth,axis=-1))
    return {key:metrics(err) for key,err in errors.items()}


if __name__ == "__main__":
    print(json.dumps(report(),indent=2))
