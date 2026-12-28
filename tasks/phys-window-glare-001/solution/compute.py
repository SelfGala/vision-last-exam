"""Infer local analyser-to-display transfer on the measured calibration grid."""
from pathlib import Path
import json
import os

import cv2 as cv
import numpy as np
from scipy.spatial.distance import cdist


def levels(folder):
    layers = [cv.imread(str(folder / f'{a:03d}.png'), 0) for a in [0, 45, 90, 135]]
    return cv.blur(np.stack(layers, axis=2).astype(np.float64), (11, 11)) / 255.


def infer(a, cal, query, width=60., ridge=1e-4):
    x, y = cal[:, :2].astype(int).T
    u, v = query.T
    m = a[y, x]
    dim = m.shape[1]
    weights = np.exp(-.5 * cdist(query, cal[:, :2], 'sqeuclidean') / width**2)
    X = (m[:, :, None] * m[:, None, :]).reshape(len(m), -1)
    lhs = (weights @ X).reshape(-1, dim, dim) + ridge * np.eye(dim)
    rhs = weights @ (cal[:, 2:3] * m)
    beta = np.linalg.solve(lhs, rhs[:, :, None])[:, :, 0]
    return np.maximum(0., (a[v, u] * beta).sum(1))


def solve(root):
    output = {}
    for folder in sorted(root.glob('pane_*')):
        meter = json.loads((folder / 'meter.json').read_text(encoding='utf-8'))
        spots = meter['spots']
        xy = np.array(list(spots.values())).reshape(-1, 2)
        est = infer(levels(folder), np.array(meter['reference_grid']), xy)
        for key, (p, q) in zip(spots, est.reshape(-1, 2)):
            # 21 is halfway between the two specified regimes.
            output[key] = 'T' if abs(p-q) < 21 else ('A' if p > q else 'B')
    return output


if __name__ == '__main__':
    root = Path(os.environ.get('VLE_WORKSPACE_DIR', '/workspace'))
    (root / 'answer.json').write_text(json.dumps(solve(root)), encoding='utf-8')
