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
import compute as model
from scipy.spatial.distance import cdist


def contour(images, anchors, cutoff):
    # Stronger than asking for an outline by hand: give the fit the one-use constraint.
    gray = images.mean(3)
    mask = gray > cutoff
    left = mask.argmax(-1)
    right = mask.shape[-1]-1-mask[:,:,::-1].argmax(-1)
    features = np.hstack([(left+right)/2, (right-left)/2]).reshape(len(images), -1, 8).mean(-1)
    n = len(images)
    slots = np.arange(n)
    known = np.rint(np.array(list(anchors.values())) * n / 360).astype(int)
    missing = np.setdiff1d(slots, known)
    # Reuse the previous Fourier dictionary with the smaller calibration set.
    modes = [0]+[j for k in list(range(1,9))+[12,16,20,24,28] for j in (k,-k)]
    phi = np.exp(2j*np.pi*np.outer(slots, modes)/n)
    dictionary = (phi[missing] @ np.linalg.pinv(phi[known],rcond=.06) @ features[list(anchors)]).real
    order = linear_sum_assignment(cdist(features[len(known):], dictionary, "sqeuclidean"))[1]
    return np.r_[known, missing[order]]


def report():
    names, images, anchors = model.load(assets)
    n = len(names)
    qry = [i for i,key in enumerate(names) if key in gold]

    def tally(pos):
        err = {names[i]: round(abs((round(float(pos[i])*360/n,2)-gold[names[i]]+180)%360-180),2)
               for i in qry}
        return [sum(x<=.91 for x in err.values()), max(err.values())]

    classic = [[t,*tally(contour(images, anchors, t))] for t in (85,110,135,160,185)]
    controls = {}
    for angle in (0, 1.145):
        tex = model.rectify(images, angle)
        scores = np.array([model.correlations(tex, k) for k in model.SHIFTS])
        rows = []
        for threshold in (.36,.38,.39,.40):
            for scale in (1.25,1.35,1.45):
                try:
                    pos, before = model.recover(scores, anchors, threshold, scale)
                    rows.append([threshold,scale,*tally(pos),tally(before)[0]])
                except np.linalg.LinAlgError:
                    rows.append([threshold,scale,"disconnected"])
        controls[str(angle)] = rows
    source = json.loads((root / "authoring" / "source.json").read_text(encoding="utf-8"))
    views = sorted(source["fields"].items(), key=lambda t:t[1]["angle"])
    order = np.array([names.index(k) for k,_ in views])
    overlap = [max(0,112-abs(u[1]["raw_y"]-v[1]["raw_y"])//4)
               for u,v in zip(views,views[1:]+views[:1])]
    near = scores[:2].max(0)
    simple = near.argmax(1)
    successors = linear_sum_assignment(-near)[1]
    seen, cycles = set(), []
    for i in order:
        count = 0
        while i not in seen:
            seen.add(i)
            count += 1
            i = successors[i]
        if count:
            cycles.append(count)
    position, initial = model.recover(scores, anchors)
    links = scores.max(0)>.4
    triples = []
    for i, h in enumerate(overlap):
        if h:
            continue
        a, b = order[i], order[(i+1)%n]
        common = np.where((links[a] | links[:,a]) & (links[b] | links[:,b]))[0]
        loc = sorted((names[k] for k in common))
        triples.append([names[a], names[b], loc])
    return dict(contour_threshold_hits_maxerr=classic,
                controls_threshold_gain_hits_maxerr_initialhits=controls,
                local_successors=int((simple[order]==np.roll(order,-1)).sum()),
                assigned_successors=int((successors[order]==np.roll(order,-1)).sum()),
                cycle_sizes=sorted(cycles, reverse=True),
                connections=int(links.sum()), adjacent_disjoint=overlap.count(0),
                examples=sorted(triples, key=lambda x:-len(x[2]))[:3],
                exact_slots=int(sum(position[i]==round(gold[names[i]]*n/360) for i in qry)),
                reference=tally(position))


if __name__ == "__main__":
    print(json.dumps(report(), indent=2))
