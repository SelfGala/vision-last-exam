"""Recover the spindle register from overlapping texture tracks on the inner flutes."""
import json
import os
from pathlib import Path

import cv2 as cv
import numpy as np
from scipy.fft import irfft, rfft

cv.setNumThreads(1)
SHIFTS = np.array([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 12])


def load(folder):
    idx = json.loads((folder / "indexes.json").read_text(encoding="utf-8"))
    names = sorted(idx["calibration"]) + sorted(idx["queries"])
    images = np.stack([cv.imread(str(folder / "views" / (key + ".png"))) for key in names])
    anchors = {names.index(key): angle for key, angle in idx["calibration"].items()}
    return names, images, anchors


def texture(images):
    # Long shiny edges slide along the helix. Prefer scratches with gradient energy on both axes.
    def blur(x, radius):
        return cv.GaussianBlur(x, (0, 0), radius)

    result = []
    for x in images.mean(-1).astype(np.float32):
        b = blur(x, .65)
        dx, dy = cv.Sobel(b, -1, 1, 0), cv.Sobel(b, -1, 0, 1)
        xx, yy, xy = blur(dx * dx, 2.5), blur(dy * dy, 2.5), blur(dx * dy, 2.5)
        weight = 2 * np.sqrt(np.maximum(xx * yy - xy * xy, 0)) / (xx + yy + 20)
        high = b - blur(b, 1.1)
        result.append(weight * high / np.sqrt(blur(high * high, 4) + .8))
    return np.stack(result)


def correlations(values, shift):
    # For a leftward displacement, compare every overlapping vertical crop by linear correlation.
    n, h, _ = values.shape

    def strips(start):
        rows = values[:, :, start:start + 120].reshape(n, h, -1, 2).mean(-1)
        rows /= np.maximum(1e-7, np.linalg.norm(rows, axis=-1, keepdims=True))
        return rfft(rows, 2 * h, axis=1).transpose(1, 0, 2).copy()

    start = 12 + shift // 2
    left = strips(start)
    right = strips(start - shift).transpose(0, 2, 1).conj().copy()
    score = np.zeros((n, n), np.float32)
    offsets = np.arange(-h + 21, h - 20)
    # Discount short overlaps and avoid building a full N by N by height tensor.
    for i in range(0, n, 40):
        corr = irfft(left[:, i:i+40] @ right, n=2*h, axis=0)[offsets]
        score[i:i+40] = (corr / (h - abs(offsets[:, None, None]) + 5)).max(0)
    np.fill_diagonal(score, -1)
    return score


def recover(scores, anchors, cutoff=.40, pixels_per_slot=1.35):
    n = scores.shape[1]
    peak = scores.max(0)
    r, c = np.where(peak > cutoff)
    votes = np.maximum(scores[:, r, c] - .30, 0) ** 3
    steps = (votes.T @ SHIFTS) / votes.sum(0) / pixels_per_slot
    weight = (peak[r, c] - cutoff + .04) ** 2
    # Solve the weighted circular difference equations with the measured anchors held fixed.
    edges = np.zeros((n, n), complex)
    edges[r, c] = weight * np.exp(-2j * np.pi * steps / n)
    edges += edges.T.conj()
    system = np.diag(np.abs(edges).sum(1)) - edges
    rhs = np.zeros(n, complex)
    fixed = list(anchors)
    system[fixed] = np.eye(n)[fixed]
    rhs[fixed] = np.exp(2j * np.pi * np.rint(np.array(list(anchors.values())) * n / 360) / n)
    phase = np.angle(np.linalg.solve(system, rhs)) * n / (2 * np.pi)
    order = np.argsort((phase + .5) % n)
    zero = min(fixed, key=anchors.get)
    order = np.roll(order, -int(np.where(order == zero)[0][0]))
    pos = order.argsort()
    initial = pos.copy()

    # Quantization imposes one use per slot. Exchange adjacent views only if the
    # total squared discrepancy on all incident motion tracks decreases.
    w, d = np.zeros((n, n)), np.zeros((n, n))
    w[r, c], d[r, c] = weight, steps

    def cost(u, candidate):
        dist = (pos[None, :] - candidate[:, None] + n // 2) % n - n // 2
        return (((dist - d[u])**2 * w[u] + (dist + d.T[u])**2 * w.T[u])).sum(1)

    for _ in range(15):
        u, v = order, np.roll(order, -1)
        gain = cost(u, pos[v]) + cost(v, pos[u]) - cost(u, pos[u]) - cost(v, pos[v])
        gain += 2 * (w[u, v] + w[v, u])
        gain[np.isin(u, fixed) | np.isin(v, fixed)] = 0
        swap = np.flatnonzero((gain < 0) & (gain < np.roll(gain, 1)) & (gain < np.roll(gain, -1)))
        if not len(swap):
            break
        other = (swap + 1) % n
        order[swap], order[other] = order[other].copy(), order[swap].copy()
        pos = order.argsort()
    return pos, initial


def rectify(images, angle=1.145):
    # An axial movement also moves the crop sideways in the camera frame.
    slope = np.tan(np.deg2rad(angle))
    mid = (images.shape[1] - 1) / 2
    mat = np.array([[1, -slope, slope * mid], [0., 1., 0.]])
    return texture(np.array([cv.warpAffine(x, mat, (144, 112), flags=cv.INTER_LINEAR,
                                           borderMode=cv.BORDER_REFLECT) for x in images]))


def solve(folder):
    names, images, anchors = load(folder)
    values = rectify(images)
    scores = np.array([correlations(values, k) for k in SHIFTS])
    pos, _ = recover(scores, anchors)
    return {key: round(360 * int(pos[i]) / len(names), 2)
            for i, key in enumerate(names) if i not in anchors}


if __name__ == "__main__":
    workspace = Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace"))
    (workspace / "answer.json").write_text(json.dumps(solve(workspace)), encoding="utf-8")
