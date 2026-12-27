"""Compare the appearance inside the inspection openings across two batches."""
import json
from pathlib import Path
import sys

import cv2 as cv
import numpy as np
from scipy.optimize import linear_sum_assignment
from scipy.spatial.distance import cdist


def solve(folder, trim=0, gray=False):
    labels = sorted(folder.glob("Ref_*.png"))
    shots = sorted(folder.glob("Shot*.png"))

    def features(paths):
        parts = []
        for f in paths:
            a = cv.imread(str(f))
            if trim:
                a = a[:, trim:-trim]
            if gray:
                a = a.mean(axis=2)
            parts.append(a.astype(np.float64).ravel())
        a = np.stack(parts)
        a -= a.mean(axis=0)
        a -= a.mean(axis=1, keepdims=True)
        return a / np.linalg.norm(a, axis=1, keepdims=True)

    costs = cdist(features(shots), features(labels), metric="sqeuclidean")
    rows, cols = linear_sum_assignment(costs)
    best = costs[rows, cols].sum()
    others = []
    for i, j in zip(rows, cols):
        alternate = costs.copy()
        alternate[i, j] = np.inf
        others.append(alternate[linear_sum_assignment(alternate)].sum())
    print("Two lowest costs", best, min(others), file=sys.stderr)
    assert min(others) > best
    return {shots[i].stem: labels[j].stem[4:] for i, j in zip(rows, cols)}


if __name__ == "__main__":
    print(json.dumps(solve(Path(sys.argv[1]))))
