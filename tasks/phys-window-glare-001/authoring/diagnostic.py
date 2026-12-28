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


def evaluate(groups, cutoff):
    right = 0
    smallest = float("inf")
    key = None
    for k, diff in groups.items():
        label = "T" if abs(diff) < cutoff else ("A" if diff > 0 else "B")
        right += int(label == gold[k])
        slack = cutoff-abs(diff) if gold[k]=="T" else (diff if gold[k]=="A" else -diff)-cutoff
        if slack < smallest:
            smallest = float(slack)
            key = k
    return {"hits":right,"worst_signed_gap":smallest,"key":key}


def report():
    controls = {}
    for folder in sorted(assets.glob("pane_*")):
        a = compute.levels(folder)
        meter = read(folder/"meter.json")
        cal = np.array(meter["reference_grid"])
        spots = meter["spots"]
        xy = np.array(list(spots.values())).reshape(-1,2)
        x,y = xy.T
        distance = cdist(xy,cal[:,:2])
        def add(label, levels):
            d = levels[::2] - levels[1::2]
            controls.setdefault(label,{}).update(zip(spots,d.tolist()))

        add("nearest calibration",cal[distance.argmin(1),2])
        add("four nearest",cal[distance.argsort(1)[:,:4],2].mean(1))
        add("distance weighted",np.average(np.broadcast_to(cal[:,2],distance.shape),
                                           weights=1/(distance**2+1),axis=1))
        for n in range(4):
            add(f"angle {n*45}",255*a[y,x,n])
        for name, im in [("min",a.min(2)), ("mean",a.mean(2)), ("max",a.max(2))]:
            add(name,255*im[y,x])
        add("global",compute.infer(a,cal,xy,width=100000))
        for width in (48,52,56,60,64,68,72):
            add(f"local {width}",compute.infer(a,cal,xy,width))
            add(f"DC {width}",compute.infer(a.mean(2,keepdims=True),cal,xy,width))
            add(f"min {width}",compute.infer(a.min(2,keepdims=True),cal,xy,width))
            add(f"angles 45 135 {width}",compute.infer(a[:,:,[1,3]],cal,xy,width))
    tests = {}
    for k,v in controls.items():
        tests[k] = evaluate(v,21)
        tests[k]["best_5_through_60"] = max(evaluate(v,t)["hits"] for t in range(5,61))
    examples = sorted(gold,key=lambda k: abs(controls["mean"][k]-controls["local 60"][k]),reverse=True)[:6]
    return {"results":tests,"examples_id_mean_fitted_gold":[
        [k,controls["mean"][k],controls["local 60"][k],gold[k]] for k in examples]}


if __name__ == "__main__":
    print(json.dumps(report(),indent=2))
