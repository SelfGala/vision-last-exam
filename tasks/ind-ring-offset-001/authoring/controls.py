"""Compare unconstrained, joint, and aperture-masked estimates."""
from pathlib import Path
import json

import cv2 as cv
import numpy as np
from scipy.optimize import linear_sum_assignment
from scipy.spatial.distance import cdist

ROOT = Path(__file__).resolve().parents[1]
FILES = ROOT / "environment/assets"


def features(paths, mask):
    x = np.stack([cv.imread(str(p))[mask] for p in paths]).astype(float)
    x = x.reshape(len(x), -1)
    x -= x.mean(axis=0)
    x -= x.mean(axis=1, keepdims=True)
    return x / np.linalg.norm(x, axis=1, keepdims=True)


def assign(costs):
    rows, cols = linear_sum_assignment(costs)
    best = float(costs[rows, cols].sum())
    others = []
    for i, j in zip(rows, cols):
        alt = costs.copy()
        alt[i, j] = np.inf
        candidate = linear_sum_assignment(alt)[1]
        others.append((float(costs[rows, candidate].sum()), candidate))
    second, alternative = min(others, key=lambda a: a[0])
    return best, cols, second, alternative


def main():
    refs = sorted(FILES.glob("Ref_*.png"))
    shots = sorted(FILES.glob("Shot*.png"))
    names = [p.stem for p in shots]
    labels = [p.stem[4:] for p in refs]
    h, w = cv.imread(str(refs[0])).shape[:2]
    yy, xx = np.indices((h, w))
    r = np.hypot(xx - (w - 1) / 2, yy - (h - 1) / 2)
    # Concentric regions at the geometric centre, in original pixel units.
    masks = {"all": r >= 0, "central r<20": r < 20, "aperture r<26": r < 26,
             "aperture r<28": r < 28, "aperture r<30": r < 30, "outside r>30": r > 30}
    fits = {}
    for name, mask in masks.items():
        cost = cdist(features(shots, mask), features(refs, mask), "sqeuclidean")
        fits[name] = cost, assign(cost)
    key = json.loads((ROOT / "tests/gt.json").read_text())
    trial = json.loads((ROOT / "authoring/blind.json").read_text())
    truth = np.array([labels.index(key[k]) for k in names])
    blind = np.array([labels.index(trial[k]) for k in names])
    for name, (cost, (first, cols, second, alternative)) in fits.items():
        local = np.argmin(cost, axis=1)
        print(name, "independent", int(sum(local == truth)), "joint", int(sum(cols == truth)),
              "best", round(first, 6), "next", round(second, 6))
        if name == "all":
            print("different in runner-up", [names[k] for k in np.where(cols != alternative)[0]])
            print("different in blind trial", [names[k] for k in np.where(cols != blind)[0]])
            print("blind cost", round(cost[np.arange(len(names)), blind].sum(), 6))
            for k, (i, j) in enumerate(zip(cols, blind)):
                if i != j:
                    print(names[k], labels[i], "vs", labels[j],
                          "blind minus winning cost", round(cost[k, j] - cost[k, i], 6))
            assert np.array_equal(cols, truth) and second > first


if __name__ == "__main__":
    main()
