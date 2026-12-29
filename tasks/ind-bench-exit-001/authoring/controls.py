"""Test catalogue correlation and major-axis fitting with and without pose hints."""
import json
import sys
from pathlib import Path

import cv2 as cv
import numpy as np

T = Path(__file__).resolve().parents[1]
A = T / "environment" / "assets"
sys.path.insert(0, str(T / "solution"))
from geometry import evaluate


def load(p):
    return json.loads(p.read_text(encoding="utf-8"))


board = load(A / "board.json")
gauges = board["gauges"]


def templates(step):
    result = {}
    for kind, (length, width) in gauges.items():
        patch = cv.imread(str(A / "catalog" / (kind + ".png")), cv.IMREAD_GRAYSCALE)
        h, w = patch.shape
        scale = 7
        nr, nc = max(6, h//scale), max(7, w//scale)
        target = cv.resize(patch, (nc, nr), interpolation=cv.INTER_AREA).astype(np.float32).ravel()
        target -= target.mean()
        target /= np.linalg.norm(target)
        x, y = np.meshgrid((np.arange(nc)+.5)*w/nc - w/2, (np.arange(nr)+.5)*h/nr - h/2)
        x, y = x.ravel()[None, :], y.ravel()[None, :]
        theta = np.deg2rad(np.arange(0, 360 if length > width else 90, step))[:, None]
        c, s = np.cos(theta), np.sin(theta)
        u = (x*c + y*s)/1.5
        v = (-x*s + y*c)/1.5
        result[kind] = (u.astype("f"), v.astype("f"), theta[:, 0], target)
    return result


def match(im, x, y, templ, families):
    best = None
    for family in families:
        u, v, angles, z = templ[family]
        rows = cv.remap(im, u + x/1.5-.5, v + y/1.5-.5, cv.INTER_LINEAR, borderMode=cv.BORDER_REFLECT)
        rows -= rows.mean(1, keepdims=True)
        scores = (rows*z).sum(1)/np.maximum(np.linalg.norm(rows, axis=1), 1e-6)
        i = scores.argmax()
        candidate = (float(scores[i]), family, float(angles[i]))
        if best is None or candidate > best:
            best = candidate
    return [x, y, best[-1], best[1]]


def pca(im, x, y, family, threshold):
    length, width = gauges[family]
    if length == width:
        return 0.
    r = int(length/3) + 1
    a, b = max(0, int(x/1.5)-r), max(0, int(y/1.5)-r)
    v, u = np.where(im[b:b+2*r, a:a+2*r] <= threshold)
    xy = np.stack([1.5*(u+a+.5)-x, y-1.5*(v+b+.5)], 1)
    xy = xy[np.linalg.norm(xy, axis=1) <= length/2.]
    unit = np.linalg.eigh(xy.T @ xy)[1][:, -1]
    return float(np.arctan2(*unit[::-1]))


def run():
    reference = load(T / "solution" / "records.json")
    truth = load(T / "tests" / "gt.json")
    choices = {}
    def store(method, b, k, pose):
        choices.setdefault(method, {}).setdefault(b, {})[k] = pose

    rough, dense = templates(6), templates(1)
    for tray, anchors in board["anchors"].items():
        im = cv.imread(str(A / "trays" / (tray+".jpg")), cv.IMREAD_GRAYSCALE)
        smoothed = cv.GaussianBlur(im, (7, 7), 1.8).astype(np.float32)
        for item, (u, v) in anchors.items():
            x, y, phi, family = reference[tray][item]
            store("anchors-NCC-6deg", tray, item, match(smoothed, u, v, rough, gauges))
            for step, model in [(6, rough), (1, dense)]:
                pose = match(smoothed, x, y, model, [family])
                store(f"true-centre-family-NCC-{step}deg", tray, item, pose)
                if np.cos(pose[2]-phi) < 0:
                    pose = [x, y, pose[2]+np.pi, family]
                store(f"also-true-polarity-NCC-{step}deg", tray, item, pose)
            for cut in (80, 115, 150):
                axis = pca(im, x, y, family, cut)
                if np.cos(axis-phi) < 0:
                    axis += np.pi
                store(f"true-centre-family-polarity-PCA-{cut}", tray, item, [x, y, axis, family])

    summary = {}
    for method, trays in choices.items():
        predictions = {k: evaluate(trays[tray], item, end, gauges)[0]
                       for k, (tray, item, end) in board["moves"].items()}
        right = sum(truth[k] == pred for k, pred in predictions.items())
        bad = [k for k, pred in predictions.items() if pred != truth[k]]
        summary[method] = {"complete_lists": right, "total": len(truth), "first_errors": bad[:5]}
    return summary


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
