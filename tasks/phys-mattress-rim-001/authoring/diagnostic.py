"""Reproduce the controls, including the prior PR's scoring model."""
import itertools
import json
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import linear_sum_assignment

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "solution"))
import compute as c


def prior(upper, bottom):
    # Same transfer and residual whitening as f541457, adapted to 24 sites.
    x, y = c.center(c.spread(upper)), c.center(bottom)
    a, b = c.rough(c.sides(x)), c.rough(y)
    order, _ = c.assign(a, b)
    for _ in range(2):
        fit = c.leave_out(x, c.align(y, order), 0.16)
        order, _ = c.assign(0.15*a + 0.85*c.rough(fit), b)
    fit = c.leave_out(x, c.align(y, order), 0.16)
    u, v = [], []
    for left, right in zip(c.modes(fit), c.modes(y)):
        error = (left - c.align(right, order)).reshape(-1, 24)
        w, q = np.linalg.eigh(error.T @ error)
        scale = (np.maximum(w, 0) + 0.2*w.mean()) ** -0.45
        u.append((left @ q) * scale)
        v.append((right @ q) * scale)

    def normalize(parts):
        z = np.concatenate(parts, axis=-1)
        return z / np.sqrt(np.linalg.norm(z, axis=-1, keepdims=True))

    return c.assign(normalize(u), normalize(v))


def alternative(costs, order):
    # Every distinct permutation must drop at least one edge of this assignment.
    rows = np.arange(c.N)
    best = costs[rows, order].sum()
    margin = np.inf
    for i, j in enumerate(order):
        modified = costs.copy()
        modified[i, j] = np.inf
        other = linear_sum_assignment(modified)[1]
        gap = costs[rows, other].sum() - best
        if gap < margin:
            margin, second = gap, other
    return float(margin), second


def main():
    mats = c.read_mats(ROOT / "environment" / "assets")
    trace, alone = {}, {}
    pred = c.match(*mats, trace=trace)
    old, _ = prior(*mats)
    raw = c.match(*mats, personal=False, trace=alone)
    methods = {
        "slot_order_only": np.tile(np.arange(c.N), (28, 1)),
        "prior_adapted": old,
        "without_subject_effect": raw,
        "without_motion": c.match(*mats, motion=False),
        "without_whitening": c.match(*mats, whiten=False),
        "final_independent": trace["joint_3"][1].argmin(2),
        **{name: p for name, (p, _) in trace.items()},
    }
    bottom = c.center(mats[1])
    direct = []
    for power, width in itertools.product((0.4, 0.5, 0.7, 1.), (2.5, 3.5, 4.5)):
        top = c.center(c.sides(c.spread(mats[0], power, width)))
        for weight in (0., 1.5, 3.):
            p, _ = c.assign(c.rough(top, weight), c.rough(bottom, weight))
            direct.append(((power, width, weight), p))

    truth = json.loads((ROOT / "tests/gt.json").read_text(encoding="utf-8"))

    def hits(p):
        return sum(truth[k] == v for k, v in c.as_answer(p).items())

    choices = [hits(p) for _, p in direct]
    gaps = []
    for i, (cost, chosen) in enumerate(zip(trace["joint_3"][1], pred)):
        gap, other = alternative(cost, chosen)
        assert gap > 0
        swaps = np.flatnonzero(chosen != other)
        def delta(mat):
            return float((mat[swaps, other[swaps]] - mat[swaps, chosen[swaps]]).sum())
        gaps.append(dict(pose=i+1, gap=round(gap, 8),
                         without_personal=round(delta(alone["joint_3"][1][i]), 8),
                         upper=(swaps+1).tolist(), correct=(chosen[swaps]+1).tolist(),
                         alternative=(other[swaps]+1).tolist()))
    assert hits(pred) == 1680
    return dict(correct={name: hits(p) for name, p in methods.items()},
                direct=dict(settings=len(choices), best=max(choices), median=float(np.median(choices)),
                            worst=min(choices), perfect=choices.count(1680),
                            best_power_width_weight=direct[int(np.argmax(choices))][0]),
                alternatives=sorted(gaps, key=lambda item: item["gap"]))


if __name__ == "__main__":
    print(json.dumps(main(), indent=2))
