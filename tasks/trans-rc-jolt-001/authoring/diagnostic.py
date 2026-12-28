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


def measure(scores, ids, logs):
    fitted = scores.min(0)
    path = linear_sum_assignment(fitted)[1]
    order = scores.argmin(0)
    names = [[logs[j], "AB"[order[i, j]]] for i, j in enumerate(path)]
    hits = [v == gold[k] for k, v in zip(ids, names)]
    return {"correct": sum(hits), "missed": [key for key, hit in zip(ids,hits) if not hit]}


def report():
    config, logs, imu = compute.data(assets)
    answer, raw, flow = compute.solve(assets)
    ids = sorted(answer)
    assert answer == gold
    cost = raw.min(0)
    row, col = linear_sum_assignment(cost)
    alternatives = []
    for i, j in enumerate(col):
        other = cost.copy()
        other[i, j] = np.inf
        new = linear_sum_assignment(other)[1]
        delta = float((cost[row, new].astype(float)-cost[row, col]).sum())
        alternatives.append((delta, [ids[x] for x in row[new != col]]))
    order = abs(raw[0, row, col] - raw[1, row, col])
    report = {"full": measure(raw, ids, logs), "cheapest_reassignment": min(alternatives),
              "smallest_order_gap": [float(order.min()), ids[order.argmin()]]}
    for rolling, translation, label in [(False, False, "single_exposure"),
                                         (False, True, "single_exposure_with_translation"),
                                         (True, False, "row_timing_only")]:
        scores = compute.bundle(flow, imu, config, ms=4, top=1050 if translation or rolling else 1080,
                                method="signed" if translation else "full",
                                rs=rolling, count=125)
        report[label] = measure(scores, ids, logs)
    return report


if __name__ == "__main__":
    print(json.dumps(report(), indent=2))
