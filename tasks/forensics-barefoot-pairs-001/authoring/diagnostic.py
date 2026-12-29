"""Print controls from the submitted files. Run from the task root."""
import json
import sys
from pathlib import Path

import cv2 as cv
import numpy as np
from scipy.optimize import linear_sum_assignment

root = Path(__file__).resolve().parents[1]
assets = root / "environment" / "assets"
sys.path.insert(0, str(root / "solution"))
gold = json.loads((root / "tests" / "gt.json").read_text(encoding="utf-8"))
cv.setNumThreads(1)
import solver


def hits(cost):
    pred = solver.assignment(cost)
    return sum(pred[k] == v for k, v in gold.items())


def alternative(cost):
    rows, targets = linear_sum_assignment(cost)
    total = cost[rows, targets].sum()
    others = []
    for i, j in zip(rows, targets):
        trial = cost.copy()
        trial[i, j] = np.inf
        cols = linear_sum_assignment(trial)[1]
        others.append((float(cost[rows, cols].sum()), cols))
    second, other = min(others, key=lambda v: v[0])
    return dict(total=round(float(total), 6), second=round(second, 6),
                margin=round(second-float(total), 6),
                changed=[[f"L{i+1:02}", f"R{targets[i]+1:02}", f"R{other[i]+1:02}"]
                         for i in rows if targets[i] != other[i]])


def report():
    l, a = solver.observations(assets, "L")
    r, b = solver.observations(assets, "R")
    rows = []
    for gamma, sigma in [(.25, 1.5), (0, 1.5), (0, 1.), (0, 2.), (.25, 1.), (.25, 2.)]:
        cube = solver.templates(l, r, gamma, sigma)
        shape, force = solver.terms(cube, a, b)
        cost = shape + .35 * force
        values = dict(gamma=gamma, sigma=sigma, trials_AA_AB_BA_BB=[hits(c) for c in cube.reshape(4,55,55)],
                      mean_template=hits(cube.mean((0, 1))), min_template=hits(cube.min((0, 1))),
                      normalized_min=hits(shape), load_only=hits(force),
                      combined_025_035_050=[hits(shape + k*force) for k in (.25, .35, .5)])
        if not rows:
            ref = alternative(cost)
            ref["shape_only_changes"] = [[key, value, gold[key]]
                                         for key, value in solver.assignment(shape).items()
                                         if value != gold[key]]
            # Hold other pairings fixed and examine the closest swap or cycle.
            for key, mat in [("shape", shape), ("force", force), ("combined", cost)]:
                def score(index):
                    return sum(mat[int(row[0][1:])-1, int(row[index][1:])-1] for row in ref["changed"])
                ref[key + "_best_and_alternative"] = [round(float(score(i)),6) for i in (1,2)]
            blind = json.loads((root / "authoring" / "visual.json").read_text(encoding="utf-8"))
            def comparison(candidate):
                changed = [k for k in gold if candidate[k] != gold[k]]
                def subtotal(mat, answer):
                    return round(sum(float(mat[int(k[1:])-1, int(answer[k][1:])-1]) for k in changed),6)
                return {"left":changed, **{name:[subtotal(mat, candidate), subtotal(mat, gold)]
                        for name, mat in [("geometry",shape),("load",force),("joint",cost)]}}
            ref["blind_vs_recorded"] = comparison(blind)
            ref["shape_vs_recorded"] = comparison(solver.assignment(shape))
        rows.append(values)
    return dict(reference=ref, controls=rows)


if __name__ == "__main__":
    print(json.dumps(report(), indent=2))
