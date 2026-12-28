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


from scipy.optimize import linprog
from scipy.sparse import csc_matrix


def report():
    shells, A = compute.load(assets / "shells")
    pieces, B = compute.load(assets / "pieces")
    import contextlib
    with contextlib.redirect_stdout(sys.stderr):
        table, _ = compute.table(A, B, scale=.5, step=3)
    n, h, s, k = table.shape

    # First permit unrelated cut planes for the two pieces on each shell.
    single = table.reshape(n, -1, k).min(axis=1)
    expected = np.array([shells.index(gold[t][0]) for t in pieces])
    rows, cols = linear_sum_assignment(np.repeat(single, 2, axis=0))
    independent = int((single.argmin(0) == expected).sum())
    capacity = int((rows // 2 == expected[cols]).sum())

    # Each column chooses a shell and two pieces. A strictly positive
    # reduced cost on every unused column proves a unique cover on this grid.
    scores, left, right, loc = compute.pairscores(table)
    m = scores.size
    i, j = np.indices(scores.shape).reshape(2, -1)
    mat = csc_matrix((np.ones(3*m), (np.r_[i, n+left[j], n+right[j]],
                                      np.tile(np.arange(m),3))), shape=(3*n,m))
    sol = linprog(scores.ravel().astype(float), A_eq=mat, b_eq=np.ones(3*n),
                  bounds=(0,None), method="highs")
    assert sol.success and np.max(abs(sol.x-sol.x.round())) < 1e-6
    mask = sol.x > .5
    # A basic dual from the first LP can tie on unused columns. Find the
    # greatest common strict slack instead, then check every column directly.
    from scipy.sparse import hstack
    dual = linprog(np.r_[np.zeros(3*n), -1.0],
                   A_ub=hstack([mat.T[~mask], np.ones((int((~mask).sum()),1))]),
                   b_ub=scores.ravel()[~mask],
                   A_eq=hstack([mat.T[mask], np.zeros((int(mask.sum()),1))]),
                   b_eq=scores.ravel()[mask], bounds=(-500,500), method="highs")
    assert dual.success
    costs = scores.ravel() - mat.T @ dual.x[:-1]
    assert np.max(abs(costs[mask])) < 1e-6 and costs[~mask].min() > 1e-6
    active = np.flatnonzero(mask) % scores.shape[1]
    assert np.array_equal(expected[left[active]], np.arange(n))
    assert np.array_equal(expected[right[active]], np.arange(n))
    for_shell = scores.argmin(1)
    angle_gaps = []
    for z, index in enumerate(active):
        a, b = left[index], right[index]
        first = table[z, :, :, a]
        second = np.roll(table[z, :, ::-1, b], h//2, axis=0)
        placement = (first+second).min(1)
        gt = gold[pieces[a]][1]
        far = np.abs((np.arange(h)*3-gt+180)%360-180) > 10
        angle_gaps.append(float(placement[far].min()-placement.min()))
    return {"columns": m, "individual_shell": independent, "capacity_only": capacity,
            "locally_preferred_pair_is_correct": int((for_shell==active).sum()),
            "whole_set_shells": int(len(active)),
            "least_unused_reduced_cost": float(costs[~mask].min()),
            "least_extra_cost_outside_angle_bound": min(angle_gaps)}


if __name__ == "__main__":
    print(json.dumps(report(), indent=2))
