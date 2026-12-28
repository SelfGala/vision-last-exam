"""Fit a sphere to the intact cap, then trace the two branches of the opening."""
import json
from pathlib import Path
import sys

import cv2 as cv
import numpy as np
from scipy.optimize import least_squares


def geometry(im):
    h, w = im.shape
    floor = np.flatnonzero(im.mean(axis=1) < im.mean() * 0.76)[0]
    edges = cv.Canny(cv.GaussianBlur(im, (5, 5), 1.15), 28, 50)
    y, x = np.where(edges[:floor - 10])
    circles = cv.HoughCircles(cv.medianBlur(im, 7), cv.HOUGH_GRADIENT, 1, h // 2,
                              param1=30, param2=32, minRadius=w // 3,
                              maxRadius=int(w * 0.45))
    c = circles[0, 0]
    def error(params):
        a, b, r = params
        return np.hypot(x - a, y - b) - r
    for band in (15, 10, 5):
        selected = np.abs(error(c)) < band
        c = least_squares(lambda v: error(v)[selected], c, loss="soft_l1").x
    return (*c, floor)


def rim(im, cx, threshold, extent, cap_top):
    y, x = np.indices(im.shape)
    x = x - cx
    # Restrict the fit using the intact cap, independently of the time of rupture.
    ok = (np.abs(x) < extent) & (y > cap_top) & (im > threshold)
    x, y = x[ok], y[ok]
    low, high = np.percentile(y[np.abs(x) < extent * 0.65], [18, 82])
    def error(z):
        m, a, b = z
        residual = y - m * x
        return np.where(np.abs(residual - a) < np.abs(residual - b),
                        residual - a, residual - b)
    m, a, b = least_squares(error, [0, low, high], loss="soft_l1", f_scale=3).x
    return m, min(a, b)


def estimate(geometry_fit, seq, threshold=157, extent=100):
    cx, cy, r, floor = geometry_fit
    slopes, levels = np.array([rim(im, cx, threshold, extent, cy - r) for im in seq]).T
    slope = np.median(slopes)
    x = cx - r * slope / np.hypot(1, slope)

    def angle(y):
        return np.arccos(np.clip((y - cy) / r, -1, 1))

    speed, start = np.polyfit(np.arange(len(seq)), angle(levels), 1)
    age = (start - angle(floor)) / speed
    return float(x), float(age)


def solve(folder, threshold=157, extent=100):
    def read(p):
        return cv.imread(str(p), cv.IMREAD_GRAYSCALE)
    cx, cy, r, floor = geometry(read(folder / "before.png"))
    seq = [read(p) for p in sorted(folder.glob("Rim*.png"))]
    x, age = estimate((cx, cy, r, floor), seq, threshold, extent)
    print("Cap, radius, edge, x, age", cx, cy, r, floor, x, age, file=sys.stderr)
    return {"x": round(float(x)), "age": round(float(age))}


if __name__ == "__main__":
    print(json.dumps(solve(Path(sys.argv[1]))))
