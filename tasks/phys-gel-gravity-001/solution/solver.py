"""Estimate the gravity condition of each photograph from the droplet profile."""
from pathlib import Path
import json
import sys

import cv2 as cv
import numpy as np


def geometry(image):
    """Group photographs by nozzle width and the bright reflection of the plate."""
    nozzle = (image[5:20, 125:168] < 83).sum(axis=1).mean()
    bright_plate = image[116:124, 7:20].mean() > 178
    if bright_plate:
        return "reflective", 109
    return ("narrow" if nozzle < 18 else "wide"), 129


def shape(image, base, level):
    # Track deviations from the light field above the drop, omitting the
    # nozzle, the outer crop margins and the horizontal substrate reflection.
    signal = cv.GaussianBlur(image, (5, 5), 1.0).astype(float)
    background = signal[4:18].mean(axis=0)
    radius = np.abs(np.arange(signal.shape[1]) - signal.shape[1] // 2)
    profile = (np.abs(signal[:base] - background) > level)
    profile &= (radius > 18) & (radius < 133)
    top = np.flatnonzero(profile.sum(axis=1) > 6)[0]
    xs = np.flatnonzero(profile.any(axis=0))
    return (base - top) / (xs[-1] - xs[0])


def solve(folder, levels=(21, 24, 27, 30), verbose=True):
    groups = {}
    for path in sorted(folder.glob("P*.png")):
        image = cv.imread(str(path), cv.IMREAD_GRAYSCALE)
        setup, base = geometry(image)
        ratios = [shape(image, base, t) for t in levels]
        groups.setdefault(setup, []).append((path.stem, ratios))

    result = {}
    for setup, rows in sorted(groups.items()):
        # Both members of every formulation pair used the same optics.
        # Within each such set, terrestrial gravity favours a flatter drop.
        assert len(rows) % 2 == 0
        scores = np.asarray([values for _, values in rows])
        order = np.argsort(scores.mean(axis=1))
        split = len(order) // 2
        margin = scores[order[split:]].min(axis=0) - scores[order[:split]].max(axis=0)
        if verbose:
            print(setup, "height/width margins", margin.round(4), file=sys.stderr)
        for i, j in enumerate(order):
            result[rows[j][0]] = "ground" if i < split else "flight"
    return result


if __name__ == "__main__":
    print(json.dumps(solve(Path(sys.argv[1])), sort_keys=True))
