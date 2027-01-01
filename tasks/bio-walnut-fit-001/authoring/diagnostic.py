"""Reconstruct from pixels before opening the answer key. No external data required."""
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
import runpy

import numpy as np
from scipy.optimize import linprog, linear_sum_assignment

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "solution"))
import compute as fit


def certify(cost, matrix, active):
    """Maximize the strict slack on all unused triples."""
    from scipy.sparse import hstack
    n = len(cost)
    mask = np.zeros(cost.shape, dtype=bool)
    mask[np.arange(n),active] = True
    chosen = mask.ravel()
    dual = linprog(np.r_[np.zeros(3*n), -1.],
                   A_ub=hstack([matrix.T[~chosen],np.ones((int((~chosen).sum()),1))]),
                   b_ub=cost.ravel()[~chosen],
                   A_eq=hstack([matrix.T[chosen],np.zeros((n,1))]),
                   b_eq=cost.ravel()[chosen], bounds=(None,None), method="highs")
    assert dual.success, dual.message
    reduced = cost.ravel() - matrix.T@dual.x[:-1]
    return dict(max_selected_residual=float(abs(reduced[chosen]).max()),
                min_unused_reduced_cost=float(reduced[~chosen].min()),
                multipliers=dual.x[:-1].tolist())


def orientation_margin(data, active, truth):
    """At each chosen pair, keep ALL coarse offsets, turns and orientations."""
    volume = data["volume"]
    names = data["pieces"]
    normals = data["normals"]
    h = volume.shape[1]
    theta = np.arange(h) * (360/h)
    wrong_face, outside = [], []
    for i, pair in enumerate(active):
        l, r = data["left"][pair], data["right"][pair]
        a = volume[i, :, :, l, :]
        b = np.roll(volume[i, :, ::-1, r, :], h//2, axis=0)
        costs = (a[:, :, :, None] + b[:, :, None, :]).min(axis=1)
        _, fl, al = truth[names[l]]
        _, fr, ar = truth[names[r]]
        by_angle = costs[:, fl, fr]
        base = float(by_angle.min())
        assert base == float(costs.min())
        wrong = np.ones((2,2), dtype=bool)
        wrong[fl,fr] = False
        wrong_face.append(float(costs[:,wrong].min()) - base)
        da = (theta - (1-2*fl)*normals[l] - al + 180.) % 360 - 180.
        db = (theta + 180. - (1-2*fr)*normals[r] - ar + 180.) % 360 - 180.
        bad = (abs(da) > 10) | (abs(db) > 10)
        outside.append(float(by_angle[bad].min()) - base)
    assert min(wrong_face) > 0 and min(outside) > 0
    return dict(min_penalty_wrong_turnover=min(wrong_face),
                min_penalty_outside_10_deg=min(outside))


def sampling():
    """A one-pixel endpoint perturbation on the longest section of each piece."""
    import cv2 as cv
    from scipy.spatial.distance import pdist
    spans = {}
    for path in sorted((ROOT / "environment/assets/pieces").glob("*.png")):
        panels = np.hsplit(cv.imread(str(path), cv.IMREAD_GRAYSCALE),3)
        hulls = [cv.convexHull(cv.findNonZero((z >= 65).astype("uint8")))[:,0] for z in panels]
        spans[path.stem] = max(pdist(hull).max() for hull in hulls)
    k = min(spans, key=spans.get)
    return dict(shortest_piece=k, span_pixels=float(spans[k]),
                endpoint_scale_deg=float(np.rad2deg(np.arcsin(2 / spans[k]))))


def report(data, root=ROOT):
    # Every choice below is fixed by the measurements before comparison to labels.
    left, right = data["left"], data["right"]
    names, pieces = data["shells"], data["pieces"]
    n = len(names)
    combined = fit.combined(data)
    proposals = {"geometry": data["collision"], "profile_at_fitted_pose": data["radial"],
                 "both": combined, "half_profile": fit.combined(data, .5),
                 "double_profile": fit.combined(data, 2.)}
    assignments = {k:fit.assign(scores, left, right) for k, scores in proposals.items()}
    active = assignments["both"]
    M = fit.incidence(n, left, right)
    proofs = {}
    for w, key in ((.5, "half_profile"), (1., "both"), (2., "double_profile")):
        check = certify(fit.combined(data, w), M, assignments[key])
        check["same_cover_as_reference"] = bool(np.array_equal(assignments[key], active))
        assert check["max_selected_residual"] < 1e-7 and check["min_unused_reduced_cost"] > 1e-6
        proofs[str(w)] = check
    singles = data["volume"].min((1,2,4))
    i, j = linear_sum_assignment(np.repeat(singles, 2, axis=0))
    nearest = singles.argmin(0)
    best_by_shell = combined.argmin(1)
    results = {k:fit.placements(data,v) for k,v in assignments.items()}
    changed = np.flatnonzero(active != assignments["geometry"])
    alternatives = {}
    for key in ("geometry", "both"):
        positions = assignments[key][changed]
        alternatives[key] = dict(
            pairs={names[i]: [pieces[left[p]], pieces[right[p]]] for i,p in zip(changed,positions)},
            collision_sum=float(data["collision"][changed,positions].sum()),
            profile_sum=float(data["radial"][changed,positions].sum()),
            combined_sum=float(combined[changed,positions].sum()))
    # Compare the predictions with the recorded CT transforms.
    grade = runpy.run_path(str(root/"tests"/"evaluate.py"))["grade"]
    truth = json.loads((root / "tests" / "gt.json").read_text(encoding="utf-8"))
    expected = np.array([names.index(truth[k][0]) for k in pieces])
    actual_pairs = {(name, frozenset(k for k in pieces if truth[k][0] == name))
                    for name in names}
    hits = sum((name, frozenset((pieces[left[p]],pieces[right[p]]))) in actual_pairs
               for name, p in zip(names,best_by_shell))
    reports = {}
    with TemporaryDirectory() as folder:
        output = Path(folder)/"answer.json"
        for method, prediction in results.items():
            output.write_text(json.dumps(prediction),encoding="utf-8")
            reward, detail = grade(output)
            moved = [k for k in pieces if prediction[k][0] != truth[k][0]]
            reports[method] = dict(reward=reward, **detail, wrong_shell_ids=moved)
    assert reports["both"]["reward"] == 1
    return dict(sampling=sampling(), single_piece_shell_ids=int((nearest == expected).sum()),
                two_slots_per_shell_ids=int((i//2 == expected[j]).sum()),
                independent_best_pairs=int(hits), triples=int(combined.size),
                assignments=reports, changed_shells=alternatives,
                pose=orientation_margin(data, active, truth),
                certificate=proofs)


if __name__ == "__main__":
    result = report(fit.evaluate_geometry(ROOT/"environment"/"assets"))
    print(json.dumps(result,indent=2))
