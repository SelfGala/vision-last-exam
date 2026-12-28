"""Compare the upper profiles of the drops within each optical setup."""
import json
from pathlib import Path
import sys

import cv2 as cv
import numpy as np
from scipy.ndimage import median_filter


def profile(image, bottom, threshold, sigma):
    # Seek local edges so that gradual changes in backlighting carry little weight.
    blur = cv.GaussianBlur(image.astype("float32"), (5, 5), sigma)
    dx = cv.Sobel(blur, cv.CV_32F, 1, 0) / 4
    dy = cv.Sobel(blur, cv.CV_32F, 0, 1) / 4
    y, x = np.indices(image.shape)
    mid = image.shape[1] // 2
    radius = abs(x - mid)
    roi = (y >= 15) & (y <= bottom) & (radius > 10) & (radius < mid - 4)
    edges = (cv.magnitude(dx, dy) > threshold) & roi
    mask = cv.dilate(edges.astype("uint8"), np.ones((3, 3), "uint8"))
    _, labels, stats, _ = cv.connectedComponentsWithStats(mask)
    surface = (labels > 0) & (stats[labels, cv.CC_STAT_AREA] >= 22) & roi
    height = np.where(surface.any(0), bottom + 1 - surface.argmax(0), 0)
    halves = np.stack([height[:mid][::-1], height[mid:]]).astype(float)
    halves = median_filter(halves, size=(1, 3), mode="nearest")
    halves[:, :13] = 0
    shoulder = np.sort(halves, axis=1)[:, -5:].mean()
    # Fill breaks in the reflected outline inward, never outward.
    curve = np.maximum.accumulate(halves[:, ::-1], axis=1)[:, ::-1].copy()
    curve[:, :13] = shoulder
    return shoulder, curve


def cap_score(shoulder, curve, cut=1/3):
    # Integrate the two half-profiles as half rings. Only a shape proxy is needed.
    radius = np.arange(curve.shape[1]) + 0.5
    cap = np.maximum(curve - cut * shoulder, 0)
    volume = np.pi * (cap * radius).sum()
    if volume <= 0:
        raise ValueError("Missing cap")
    return (1 - cut) * shoulder / np.cbrt(volume)


def metrics(img, row, *, sigma=0.9, shift=0, levels=(18, 20, 22, 24, 26), cut=1/3):
    values = []
    for level in levels:
        h, curve = profile(img, row + shift, level, sigma)
        if h <= 0:
            continue
        score = cap_score(h, curve, cut)
        length = (1 - cut) * h / score
        values.append((length, score))
    if len(values) < 2:
        raise ValueError("Insufficient surface contrast")
    return tuple(map(float, np.median(values, axis=0)))


def bands(measurements, ratio=2.0):
    # Split only at a marked change of size with an even count on each side.
    order = sorted(measurements, key=lambda p: measurements[p][0])
    starts = [0]
    for j in range(2, len(order), 2):
        small, large = (measurements[p][0] for p in order[j-1:j+1])
        if (large / small)**3 > ratio:
            starts.append(j)
    return [order[a:b] for a, b in zip(starts, starts[1:] + [len(order)])]


def classify(measurements, ratio=2.0):
    out = {}
    for subset in bands(measurements, ratio):
        order = sorted(subset, key=lambda p: -measurements[p][1])
        n = len(order) // 2
        if measurements[order[n-1]][1] <= measurements[order[n]][1]:
            raise ValueError("Unresolved split")
        for i, key in enumerate(order):
            out[key] = "flight" if i < n else "ground"
    return out


def solve(folder, ratio=2.0, **kwargs):
    settings = json.loads((folder / "setups.json").read_text(encoding="utf-8"))
    output = {}
    for group in settings.values():
        values = {}
        for name in group["images"]:
            image = cv.imread(str(folder / (name + ".png")), cv.IMREAD_GRAYSCALE)
            values[name] = metrics(image, group["bottom"], **kwargs)
        output.update(classify(values, ratio))
    return dict(sorted(output.items()))


if __name__ == "__main__":
    print(json.dumps(solve(Path(sys.argv[1]))))
