"""Reproduce the nine 8925dec controls, the swap witness and feature ablations."""
from pathlib import Path
import hashlib
import json
import sys

import numpy as np
from scipy.optimize import linear_sum_assignment
from scipy.spatial.distance import cdist

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "solution"))
import solver
from cycles import optimize, solve, PAIRS

assets = root / "environment" / "assets"
labels = json.loads((root / "tests" / "gt.json").read_text(encoding="utf-8"))
truth = np.array([[int(x[2:])-1 for x in [k, *labels[k]]] for k in sorted(labels)])


def score(groups):
    good = groups == truth
    complete = int(good.all(1).sum())
    return dict(links=int(good[:, 1:].sum()), walkers=complete, reward=int(complete == 55))


def pairwise(costs):
    # Five independent assignments to LA. Also count perfect edges for any other anchor.
    maps = np.array([linear_sum_assignment(c)[1] for c in costs])
    groups = np.column_stack([np.arange(55), maps[:5].T])
    edges = [int((p[truth[:, i]] == truth[:, j]).sum())
             for p, (i, j) in zip(maps, PAIRS)]
    return dict(direct=score(groups), correct_per_edge=edges)


def swap_delta(costs):
    # All other walker labels held fixed. Change only which group takes LB42 and LB19.
    x = truth[[48, 49]].copy()
    y = x.copy()
    y[:, 1] = x[::-1, 1]
    def cost(a):
        return sum(c[a[:, i], a[:, j]].sum() for c, (i, j) in zip(costs, PAIRS))
    return float(cost(y)-cost(x))


def lower_cost_alternative(costs):
    # Search for an explicit strictly better feasible cover under the ablated cost.
    # Its existence is enough to rule out a ground-truth optimum.
    edges = [c[np.ix_(truth[:, i], truth[:, j])] for c, (i, j) in zip(costs, PAIRS)]
    for mask in range(1, 32):
        moving = [i for i in range(6) if mask & (1 << i)]
        weights = sum(m if i in moving else m.T for m, (i, j) in zip(edges, PAIRS)
                      if (i in moving) != (j in moving))
        a, b = linear_sum_assignment(weights)
        gain = np.trace(weights)-weights[a, b].sum()
        if gain > 1.e-6:
            return dict(sets=[solver.BANKS[i] for i in moving], gain=float(gain),
                        permute_rows={str(i+1): int(j+1) for i, j in zip(a, b) if i != j})
    return None


def joint(costs):
    groups, _, _, objective, _ = optimize(costs)
    return dict(**score(groups), cost=objective,
                wrong=[k for k, row in solver.answer(groups).items() if labels[k] != row])


def timing_control(steps, shape, time, impulse):
    # Keep every spread sample in every step but remove the phase at which it arose.
    raw = [solver.loading(x)[2] for x in steps]
    curves = [np.sort(t, axis=1) for t in raw]
    keep = []
    for i, j in PAIRS:
        baseline = np.median(cdist(raw[i], raw[j], "sqeuclidean"))
        keep.append(cdist(curves[i], curves[j], "sqeuclidean") / baseline)
    results = {}
    for name, d in [("fixed_scale", np.asarray(keep)), ("rescaled", solver.distances(curves))]:
        costs = shape + .2*(time+impulse) + .15*d*solver.SAME_PACE[:, None, None]
        results[name] = dict(**joint(costs), lower_cost=lower_cost_alternative(costs))
    return results


def controls(steps, geometry=solver.geometry):
    time, impulse, spread = solver.dynamics(steps)
    rows = []
    for sigma in (1., 1.5, 2.):
        shape = geometry(steps, sigma)
        if sigma == 1.5:
            center = shape
        for weight in (.25, .35, .50):
            costs = shape + weight*time
            rows.append(dict(sigma=sigma, load_weight=weight, **pairwise(costs),
                             swapped_minus_true=swap_delta(costs)))
    full = center + .2*(time+impulse) + .15*spread
    area = solver.distances([(x > 0).sum((2, 3)).astype(float) for x in steps])
    ordered_load = [solver.loading(x)[0] for x in steps]
    sorted_load = solver.distances([np.sort(z, axis=1) for z in ordered_load])
    other = {
        "shape_only": center,
        "time_only": time,
        "without_shape": full-center,
        "shape_plus_sorted_load": center + .35*sorted_load,
        "shape_plus_load_and_area": center + .35*time + .15*area,
        "replace_spread_with_area": full - .15*spread + .15*area,
        "euclidean_load": center + .35*np.sqrt(time),
        "log1p": np.log1p(center) + .35*np.log1p(time),
    }
    compare = {
        "old_default": center + .35*time,
        "without_recording_clock": full - .2*time,
        "without_impulse_load": full - .2*impulse,
        "without_spread": full - .15*spread,
    }
    outcomes = {}
    for w in (.10, .15, .20):
        cost = center + .2*(time+impulse) + w*spread
        groups, cert = solve(cost)
        outcomes[str(w)] = dict(**score(groups), **cert)
    return dict(edge_order=[solver.BANKS[i]+"-"+solver.BANKS[j] for i, j in PAIRS],
                old_nine=rows, full_direct=pairwise(full), full_joint=outcomes,
                sorted_spread=timing_control(steps, center, time, impulse),
                joint_ablation={k: joint(c) for k, c in compare.items()},
                other_controls={k: dict(**pairwise(c), counterexample=lower_cost_alternative(c))
                                for k, c in other.items()},
                swapped_minus_true={k: swap_delta(c) for k, c in
                                    dict(shape=center, time=time, impulse=impulse,
                                         spread=spread, full=full).items()})


def metadata():
    # No images are decoded or read in this control. Match only byte-size ranks.
    sizes = np.array([[(assets / f"{p}{i:02d}.png").stat().st_size for i in range(1, 56)]
                      for p in solver.BANKS])
    order = np.argsort(sizes, axis=1, kind="stable")
    return dict(byte_rank=score(order[:, np.argsort(order[0])].T),
                same_number=score(np.tile(np.arange(55)[:, None], (1, 6))))


def encoding(steps):
    codes = []
    for path in assets.glob("*.png"):
        blob = path.read_bytes()
        ptr = 8
        while ptr < len(blob):
            codes.append(blob[ptr+4:ptr+8].decode("ascii"))
            ptr += 12 + int.from_bytes(blob[ptr:ptr+4], "big")
    gcd = [int(np.gcd.reduce(np.unique(s))) for bank in steps for s in bank]
    histogram = [np.stack([np.bincount(s.ravel(), minlength=256)[1:] for s in bank])
                 for bank in steps]
    return dict(sheets=len(gcd), chunks=sorted(set(codes)), unit_gcd=gcd.count(1),
                intensity_histogram=pairwise(solver.distances([np.sqrt(h) for h in histogram])))


def run(geometry=solver.geometry):
    names = {p.name for p in assets.iterdir()}
    manifest = json.loads((root / "authoring" / "manifest.json").read_text(encoding="utf-8"))
    paths = {"instruction.md": root / "instruction.md"}
    paths.update({"workspace/"+s: assets/s for s in names})
    assert {k: hashlib.sha256(p.read_bytes()).hexdigest() for k, p in paths.items()} == manifest
    steps = solver.series(assets)
    return dict(metadata=metadata(), encoding=encoding(steps), **controls(steps, geometry))


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
