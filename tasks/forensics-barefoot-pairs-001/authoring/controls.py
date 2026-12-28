"""Which pressure regions resolve the cyclic swap? Uses only the release PNGs."""
from pathlib import Path
from itertools import permutations
import sys
import json

import numpy as np
import cv2 as cv
from scipy.optimize import linear_sum_assignment

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "solution"))
from solver import matrix


def total(a, order):
    return a[np.arange(len(order)), order].sum()


def main():
    cv.setNumThreads(1)
    left, right = [[cv.imread(str(f), -1) for f in sorted(
        (ROOT / "environment/assets").glob(prefix + "??.png"))] for prefix in "LR"]
    scores = matrix(left, right)
    uncompressed = matrix(left, right, gamma=1.0)
    mask = matrix([np.uint16(v > 0)*65535 for v in left],
                  [np.uint16(v > 0)*65535 for v in right])
    # Contact areas alone (numbers of active sensors).
    area = lambda imgs: np.array([np.count_nonzero(image) // 54 for image in imgs])
    area_dist = abs(area(left)[:, None] - area(right)[None, :])

    def order(file):
        labels = json.loads((ROOT / file).read_text(encoding="utf8"))
        return np.array([int(labels[key][1:])-1 for key in sorted(labels)])

    key = order("tests/gt.json")
    trial = order("authoring/blind.json")
    for desc, sim in (("area", -area_dist), ("silhouette", mask),
                      ("linear pressure", uncompressed), ("fourth-root pressure", scores)):
        row = sim.argmax(axis=1)
        joint = linear_sum_assignment(-sim)[1]
        print(desc, "local", int(sum(row == key)), "distinct", len(set(row)),
              "joint", int(sum(joint == key)))
    print("full and blind totals", round(total(scores, key), 6), round(total(scores, trial), 6))
    rows = np.where(trial != key)[0]
    assert len(rows) == 3
    candidates = sorted(((total(scores[rows], perm), perm)
                         for perm in permutations(key[rows])), reverse=True)
    print("L rows", (rows+1).tolist())
    for score, perm in candidates:
        print("R", (np.array(perm)+1).tolist(), "subtotal", round(score, 6))
    assert np.array_equal(key[rows], candidates[0][1])
    print("sum lost on blind cycle", round(total(scores, key)-total(scores, trial), 6))


if __name__ == "__main__":
    main()
