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


from collections import Counter
from scipy.interpolate import CubicSpline


def report():
    files = read(base / "authoring" / "manifest.json")
    count = Counter(files.values())
    repeats = sorted([u for u, v in files.items() if count[v] > 1])
    index = read(assets / "indexes.json")
    pred = {}
    gaps = []

    for name, info in index.items():
        angles = np.array(list(info["calibration"].values()))
        bins = info["slots"]
        grid = np.arange(bins) * 360 / bins
        keys = list(info["groups"])
        filenames = np.array(list(info["groups"].values()))
        known = list(info["calibration"])
        assert not set(known) & set(repeats)
        keep = ~np.isin(filenames, repeats)
        data, thumbs, mass = [], [], []
        for file in known + list(filenames.ravel()):
            im = cv.imread(str(assets / file), 0)
            thumbs.append(cv.resize(im,(48,60),interpolation=cv.INTER_AREA).ravel())
            mass.append(im.mean())
            data.append(compute.observation(assets / file))
        y = np.array(data[:len(known)])
        avg = y.mean(0)
        y -= avg
        _, s, vh = np.linalg.svd(y, full_matrices=False)
        p = vh.T / np.sqrt(s**2 + (.05*s[0])**2)
        freq = [0] + [k for j in list(range(1,9)) + [12,16,20,24,28] for k in (j,-j)]

        def basis(a):
            return np.exp(1j * np.outer(np.radians(a), freq))

        model = (basis(grid) @ np.linalg.pinv(basis(angles), rcond=.06) @ y).real
        q = np.array(data[len(known):]) - avg

        def tally(label, cost, exclude=False):
            d = cost.reshape(-1, 5, bins)
            if exclude:
                d = d * keep[..., None]
            total = sum(np.roll(d[:, j], -25*j, axis=1) for j in range(5))
            result = pred.setdefault(label, {})
            for query, curve in zip(keys, total):
                result[query] = float(grid[curve.argmin()])
                if label == "omit repeated masks":
                    far = abs((grid - gold[query]+180)%360-180) > 3
                    gaps.append((float(curve[far].min()/curve.min()), query))

        harmonic = cdist(q @ p, model @ p, "sqeuclidean")
        tally("harmonic", harmonic)
        tally("omit repeated masks", harmonic, True)
        tally("unweighted harmonic", cdist(q, model, "sqeuclidean"))
        for label, array in (("thumbnail", np.array(thumbs)), ("center and width", np.array(data)),
                             ("area", np.array(mass)[:,None])):
            x = array[:len(known)]
            scored = array[len(known):]
            interp = CubicSpline(np.r_[angles,360.], np.vstack([x,x[:1]]), bc_type="periodic")(grid)
            tally(label+" cubic", cdist(scored, interp, "sqeuclidean"))
            corr = lambda A: (A-A.mean(1,keepdims=True))/(A.std(1,keepdims=True)+1e-8)
            if x.shape[1] > 1:
                tally(label+" correlation cubic", cdist(corr(scored),corr(interp),"sqeuclidean"))

    def summary(values):
        err = np.array([abs((values[k]-v+180)%360-180) for k,v in gold.items()])
        return {"correct": int(sum(err<=3)), "max": float(err.max())}

    return {"duplicate_masks":repeats, "smallest_outside_ratio_query":min(gaps),
            "controls":{k:summary(v) for k,v in pred.items()}}


if __name__ == "__main__":
    print(json.dumps(report(), indent=2))
