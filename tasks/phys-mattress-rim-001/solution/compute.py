"""Match pressure changes across a mattress. Only PNGs enter the fit."""
import json
import os
from pathlib import Path

import cv2
import numpy as np
from scipy.optimize import linear_sum_assignment
from scipy.spatial.distance import cdist

N = 60


def tiles(path, height, width):
    pic = cv2.imread(str(path), cv2.IMREAD_UNCHANGED).astype(float)
    block = pic.reshape(6, height, 10, 3, width).transpose(0, 2, 3, 1, 4)
    return block.reshape(N, 3, height, width)


def read_mats(root):
    a = [tiles(f, 64, 27) for f in sorted(root.glob("U*.png"))]
    b = [tiles(f, 12, 6) for f in sorted(root.glob("D*.png"))]
    return np.stack(a) / 500, sides(np.stack(b)) / 10 + 475


def sides(maps):
    return maps[..., [0, -1]].reshape(*maps.shape[:-2], 24)


def spread(upper, power=0.5, width=3.5):
    # Separable footprint in upper pixels, including a small longitudinal offset.
    rows = np.arange(12) * 5.2 + 5.8
    cols = (np.arange(6) - 2.5) * 4.3 + 13
    h = np.exp(-0.5 * ((np.arange(64) - rows[:, None]) / width) ** 2)
    w = np.exp(-0.5 * ((np.arange(27) - cols[:, None]) / width) ** 2)
    return h @ (upper ** power) @ w.T


def center(a):
    return a - a.mean((1, 2), keepdims=True)


def unit(a):
    flat = a.reshape(len(a), N, -1)
    return flat / np.maximum(1.e-9, np.linalg.norm(flat, axis=-1, keepdims=True))


def rough(x, weight=1.5):
    return unit(np.concatenate([x, weight * np.diff(x, axis=2)], axis=2))


def assign(left, right):
    costs = np.stack([cdist(x, y, "sqeuclidean") for x, y in zip(left, right)])
    return np.stack([linear_sum_assignment(c)[1] for c in costs]), costs


def align(a, perm):
    return a[np.arange(len(a))[:, None], perm]


def leave_out(x, y, ridge):
    # Each design matrix contains 60 records at three time points.
    # Subtract one pose's sufficient statistics before fitting its transfer.
    h = x.reshape(len(x), -1, 72)
    k = y.reshape(len(y), -1, 24)
    lhs = h.transpose(0, 2, 1) @ h
    rhs = h.transpose(0, 2, 1) @ k
    penalty = ridge * np.trace(lhs.sum(0)) / 72
    reg = lhs.sum(0) - lhs + penalty * np.eye(72)
    beta = np.linalg.solve(reg, rhs.sum(0) - rhs)
    return (h @ beta).reshape(y.shape)


def subject_effect(residual):
    # The same upper slot recurs in the other 27 poses.
    pose = residual.mean(2, keepdims=True)
    return (pose.sum(0) - pose) / (len(pose) - 1)


def modes(x):
    a, b, c = x.transpose(2, 0, 1, 3)
    return [(a+b+c)/np.sqrt(3), (a-c)/np.sqrt(2), (a-2*b+c)/np.sqrt(6)]


def features(pred, obs, perm, whiten=True, motion=True):
    u, v = [], []
    for a, b in zip(modes(pred), modes(obs)):
        if whiten:
            diff = (a - align(b, perm)).reshape(-1, 24)
            values, axes = np.linalg.eigh(diff.T @ diff)
            # Estimate noise in the static profile and the two motions separately.
            scale = (np.maximum(0., values) + 0.2 * values.mean()) ** -0.5
            a, b = (a @ axes) * scale, (b @ axes) * scale
        u.append(a)
        v.append(b)
        if not motion:
            break
    return unit(np.concatenate(u, -1)), unit(np.concatenate(v, -1))


def match(upper, lower, power=0.5, width=3.5, ridge=0.04, personal=True,
          whiten=True, motion=True, trace=None):
    x, y = center(spread(upper, power, width)), center(lower)
    if not motion:
        x = np.repeat(x.mean(2, keepdims=True), 3, axis=2)
        y = np.repeat(y.mean(2, keepdims=True), 3, axis=2)
    first, target = rough(sides(x)), rough(y)

    def stage(label, left, right):
        perm, costs = assign(left, right)
        if trace is not None:
            trace[label] = perm, costs
        return perm

    perm = stage("spread", first, target)
    for i in range(2):
        fit = leave_out(x, align(y, perm), ridge)
        perm = stage(f"transfer_{i+1}", 0.15 * first + 0.85 * rough(fit), target)
    for i in range(3):
        paired = align(y, perm)
        fit = leave_out(x, paired, ridge)
        if personal:
            fit += subject_effect(paired - fit)
        u, v = features(fit, y, perm, whiten, motion)
        perm = stage(f"joint_{i+1}", u, v)
    return perm


def as_answer(perm):
    return {f"U{p:02d}_{i:02d}": f"D{p:02d}_{j+1:02d}"
            for p, row in enumerate(perm, 1) for i, j in enumerate(row, 1)}


def solve(root):
    return as_answer(match(*read_mats(root)))


if __name__ == "__main__":
    root = Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace"))
    (root/"answer.json").write_text(json.dumps(solve(root)) + "\n", encoding="utf-8")
