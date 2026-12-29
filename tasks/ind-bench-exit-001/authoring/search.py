"""Local centre and axis search from public anchors, without source pose hints."""
import json
import sys
from pathlib import Path

import cv2 as cv
import numpy as np

# Import the same template builder with its public catalog and gauges.
from controls import A, board, gauges, templates, evaluate


def fit(im, u, v, model, candidates, step=12, angle=None):
    best = (-2.,)
    cell = np.arange(-step, step+1, step)
    dx, dy = np.meshgrid(cell, cell)
    for family in candidates:
        xx, yy, theta, target = model[family]
        if angle is not None:
            valid = np.abs(np.angle(np.exp(1j*(theta-angle)))) <= np.deg2rad(7.01)
            xx, yy, theta = xx[valid], yy[valid], theta[valid]
        x = (u+dx.ravel())/1.5 - .5
        y = (v+dy.ravel())/1.5 - .5
        points = xx.shape[-1]
        xf = (xx[None, :, :] + x[:, None, None]).reshape(-1, points).astype(np.float32)
        yf = (yy[None, :, :] + y[:, None, None]).reshape(-1, points).astype(np.float32)
        signal = cv.remap(im, xf, yf, cv.INTER_LINEAR, borderMode=cv.BORDER_REFLECT)
        signal -= signal.mean(1, keepdims=True)
        scores = (signal*target).sum(1)/np.maximum(np.linalg.norm(signal, axis=1), 1e-6)
        which = scores.argmax()
        i, j = divmod(which, len(theta))
        candidate = (float(scores[which]), family, float(theta[j]),
                     float(u+dx.ravel()[i]), float(v+dy.ravel()[i]))
        if candidate > best:
            best = candidate
    return best


def public_predictions():
    rough, fine = templates(6), templates(1)
    targets = {(name, key) for name, key, end in board["moves"].values()}
    output = {}
    for name, marks in board["anchors"].items():
        im = cv.imread(str(A / "trays" / (name+".jpg")), cv.IMREAD_GRAYSCALE)
        image = cv.GaussianBlur(im, (7, 7), 1.8).astype(np.float32)
        found = {}
        for key, (u, v) in marks.items():
            # Give a queried object the benefit of knowing it is one of the longer fasteners.
            choices = [k for k, (l, w) in gauges.items() if l > w and l > 200] if (name, key) in targets else gauges
            _, kind, angle, x, y = fit(image, u, v, rough, choices)
            for step in (6, 3):
                _, kind, angle, x, y = fit(image, x, y, fine, [kind], step, angle)
            found[key] = [x, y, angle, kind]
        output[name] = found
    return {k: evaluate(output[name], item, end, gauges)[0]
            for k, (name, item, end) in board["moves"].items()}


if __name__ == "__main__":
    cv.setNumThreads(1)
    result = public_predictions()
    Path(sys.argv[1]).write_text(json.dumps(result, indent=2)+"\n", encoding="utf-8")
