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


def check():
    top, edge, bounds = compute.inputs(assets)
    fitted, measured, perm, _ = compute.learned(top,edge,bounds,p=.5)
    u, v = compute.scoreZ(fitted,measured,perm[-1],normal=.5)
    actual = np.array([i//28*28+int(gold[f"U{i//28+1:02d}_{i%28+1:02d}"][-2:])-1
                       for i in range(len(top))])
    full, costs = compute.assign_nested(u,v,bounds)
    assert np.array_equal(full,actual)
    modes = {}
    for name, options in [("static", {"delta":0}), ("no_whitening",{"method":"plain"}),
                          ("full",{}), ("no_middle", {"mult":0.})]:
        a, b = compute.scoreZ(fitted,measured,perm[-1],normal=.5,**options)
        assignment, _ = compute.assign_nested(a,b,bounds)
        modes[name] = int((assignment==actual).sum())

    # Enumerate every within-session two-tile exchange, with all others fixed.
    X, Y = [x.reshape(len(u),3,-1) for x in (u, v[full])]
    pairs = np.triu_indices(28,1)
    i, j = [np.concatenate([z+b for b in bounds[:-1]]) for z in pairs]
    delta = 2*((X[i]-X[j])*(Y[i]-Y[j])).sum(-1)
    p = delta.sum(1).argmin()
    names = ["U%02d_%02d" % (z//28+1,z%28+1) for z in [i[p],j[p]]]
    return {"matches":modes, "pairs_checked":len(i),
            "hardest_swap":[[n,gold[n]] for n in names],
            "extra_cost_static_end_middle":delta[p].tolist(),
            "extra_cost_total":float(delta[p].sum())}


if __name__ == "__main__":
    print(json.dumps(check(),indent=2))
