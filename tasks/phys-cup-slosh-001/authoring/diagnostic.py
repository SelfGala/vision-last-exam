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


def assignment(cost):
    return linear_sum_assignment(cost)[1]


def cycle_margin(cost, chosen):
    # Every different bijection omits at least one chosen edge.
    rows = np.arange(len(chosen))
    best = cost[rows, chosen].sum()
    candidates = []
    for i, j in enumerate(chosen):
        alt = cost.copy()
        alt[i, j] = np.inf
        new = assignment(alt)
        delta = float(cost[rows, new].sum() - best)
        candidates.append((delta, i, new))
    return min(candidates, key=lambda item: item[0])


def report():
    cups, logs, images, tracks = compute.load(assets)
    actual = np.array([logs.index(gold[k]) for k in cups])
    groups = []
    for idx, tr in enumerate(tracks):
        hit = next((s for s in groups if np.array_equal(tr[:, :3], tracks[s[0]][:, :3])), None)
        if hit is None:
            groups.append([idx])
        else:
            hit.append(idx)
    horiz = [[logs[x] for x in g] for g in groups if len(g) > 1]
    shapes = np.array([compute.curve(im) for im in images])
    scores, shifts = compute.estimate(images, tracks)
    winners = assignment(scores)
    assert np.array_equal(winners, actual)
    gap, _, alternate = cycle_margin(scores, winners)
    changes = [[cups[i], logs[a], logs[b]] for i, (a,b) in enumerate(zip(winners, alternate)) if a != b]

    # Assume the examiner even tells us the correct horizontal family.
    # Can we resolve exactly the two trios and pair by ranking a single statistic?
    metrics = {}
    for fun in ("peak", "range", "rms", "variation"):
        def summary(x):
            if fun == "peak":
                return abs(x).max()
            if fun == "range":
                return np.ptp(x)
            if fun == "rms":
                return np.sqrt(np.mean(x*x))
            return abs(np.diff(x)).mean()

        for col, name in enumerate(("tilt", "crest")):
            for reverse in (False, True):
                hits = 0
                for g in groups:
                    if len(g) < 2:
                        continue
                    samples = [list(actual).index(i) for i in g]
                    obs = [summary(shapes[i, col]) for i in samples]
                    predicted = [summary(tracks[i][:, 3]) for i in g]
                    order = np.argsort(predicted)
                    if reverse:
                        order = order[::-1]
                    hits += int((np.argsort(obs) == order).sum())
                metrics[f"{fun} {name} reverse={reverse}"] = hits

    tests = []
    for d, omega, weight in itertools.product((.006, .012, .018, .024), (18.7, 18.9, 19.1), (.2, .35, .5)):
        cost, _ = compute.estimate(images, tracks, d, omega, weight)
        tests.append([d, omega, weight, int((assignment(cost) == actual).sum())])
    same = []
    for g in groups:
        if len(g) < 2:
            continue
        for i in g:
            z = list(actual).index(i)
            same.append([cups[z], logs[i], round(float(abs(shapes[z,0]).max()), 3),
                         round(float(abs(tracks[i][:,3]).max()), 4)])
    return {"identical_xy": horiz, "within_group_ranking_of_8": metrics,
            "cup_motion_peak_tilt_peak_z": same, "full_matches": len(winners),
            "independent_minima": int((scores.argmin(1) == actual).sum()),
            "cost_gap": gap, "closest_exchange": changes,
            "damping_omega_weight_matches": tests}


if __name__ == "__main__":
    print(json.dumps(report(), indent=2))
