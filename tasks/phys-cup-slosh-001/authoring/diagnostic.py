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
from itertools import product
import compute as model


def hits(ids, cost):
    pairs, _ = model.match(cost)
    ans = model.answer(ids, pairs)
    return sum(ans[k] == v for k, v in gold.items())


def gap(ids, cost):
    pairs, optimum = model.match(cost)
    answer = model.answer(ids, pairs)
    best, second = min([model.match(cost, edge) for edge in pairs], key=lambda p:p[1])
    other = model.answer(ids, best)
    return dict(optimum=round(optimum, 6), second=round(second, 6), gap=round(second-optimum,6),
                changes=[[k, answer[k], other[k]] for k in sorted(answer) if answer[k] != other[k]])


def earlier(ids, images, tracks):
    # Give the previous two-feature model all true strip pairs.
    # Without the middle of the cup its visible crest is the higher strip.
    order = [next(i for i, key in enumerate(ids[1]) if gold[key] == gold[l]) for l in ids[0]]
    left, right = model.measure(images)
    tilt = right[order] - left
    crest = np.maximum(left, right[order])
    result = []
    for damping, freq in product((.006, .012, .018, .024), (18.7, 18.9, 19.1)):
        wave = model.predict(tracks, damping, freq)
        err_t = wave[None,:,:,1] - tilt[:,None,None]
        err_c = np.linalg.norm(wave, axis=2)[None] - crest[:,None,None]
        for weight in (.2, .35, .5):
            cost = np.mean(np.log1p((err_t/3)**2) + weight*np.log1p((err_c/3)**2), axis=-1).min(2)
            ix = linear_sum_assignment(cost)[1]
            count = sum(gold[l] == ids[2][j] for l, j in zip(ids[0], ix))
            result.append([damping, freq, weight, count])
    return result


def report():
    *ids, images, tracks = model.load(assets)
    groups = {}
    for k, tr in zip(ids[2], tracks):
        groups.setdefault(tr[:, :3].tobytes(), []).append(k)
    wave = model.predict(tracks)
    y = model.measure(images)
    cost = model.costs(y, wave)
    first = [np.unravel_index(row.argmin(), row.shape) for row in cost]
    independent = sum(gold[l] == gold[ids[1][j]] == ids[2][k] for l, (j,k) in zip(ids[0], first))
    no_z = model.predict(tracks, vertical=False)
    controls = {"tilt_only": hits(ids, model.costs(y, wave, both=False)),
                "no_vertical_drive": hits(ids, model.costs(y, no_z)),
                "no_clipping": hits(ids, model.costs(y, wave, clip=False)),
                "reference": hits(ids, cost)}
    # Keep the same physics and one-use constraints. Vary how the two strips are compared.
    l, r = [np.log1p((e/3)**2).mean(-1) for e in model.residuals(y, wave)]
    controls["separate_starts"] = hits(ids, l.min(-1)[:,None] + r.min(-1)[None])
    controls["shared_start_separate_losses"] = hits(ids, (l[:,None] + r[None]).min(-1))
    # Simple threshold area or first dark pixel, with the *same* optimal physics and assignment.
    rows = []
    gray = images[..., :2].mean(-1)
    for level in (70, 90, 110, 130, 150):
        dark = gray < level
        area = (96 - (124-dark.sum(-2)).mean(-1))/2.8
        edge = (96 - np.median(np.where(dark.any(-2), dark.argmax(-2), 124), -1))/2.8
        rows.append([level, hits(ids, model.costs(area, wave)), hits(ids, model.costs(edge, wave))])
    # Contrast with direct matching to transverse acceleration (no dynamic response).
    static = []
    ts = np.arange(156)*1001/24000
    for track in tracks:
        x = np.stack([np.interp(ts, track[:,0], a, right=0.) for a in track[:,1:4].T])
        static.append(-42*x[:2]/(9.81+x[2]))
    direct = np.lib.stride_tricks.sliding_window_view(np.array(static),24,axis=2)
    controls["instantaneous_acceleration"] = hits(ids, model.costs(y, direct))
    simple = []
    for level in (70,90,110,130,150):
        dark = (gray < level).mean((-1,-2))
        centered = dark-dark.mean(-1,keepdims=True)
        corr = centered[0]@centered[1].T
        denom = np.linalg.norm(centered[0],axis=1)[:,None]*np.linalg.norm(centered[1],axis=1)[None]
        corr /= np.maximum(denom,1e-9)
        def paired(mat):
            assigned = linear_sum_assignment(mat)[1]
            return sum(gold[l]==gold[ids[1][r]] for l,r in zip(ids[0],assigned))
        simple.append([level,paired(-corr),paired(corr),paired(-abs(corr))])
    stable = [[lvl, hits(ids, model.costs(model.measure(images, lvl), wave))]
              for lvl in (90, 100, 104, 110, 114, 120, 130)]
    return dict(identical_xy=[v for v in groups.values() if len(v)>1],
                left_local_triplets=independent, area_correlation_pos_neg_abs=simple, ablations_correct_strips=controls,
                threshold_area_first_dark=rows, integrated_edge_levels=stable,
                closest=gap(ids, cost),
                closest_table=[[ids[0][a],ids[1][b],round(float(cost[a,b,0]),6),round(float(cost[a,b,7]),6)]for a,b in [(0,0),(8,14)]], previous_model_known_pairs=earlier(ids, images, tracks))


if __name__ == "__main__":
    print(json.dumps(report(), indent=2))
