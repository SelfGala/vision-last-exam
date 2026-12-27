"""Reunite prints using only the 36 released PNGs."""
from pathlib import Path
import json
import sys

import cv2 as cv
import numpy as np
from scipy.optimize import linear_sum_assignment


def center(image):
    # Downsample by an integer divisor of both sensor cell dimensions.
    h, w = image.shape
    p = cv.resize(image, (w // 3, h // 3), interpolation=cv.INTER_AREA)
    p = p.astype(np.float32) / 65535
    y, x = np.nonzero(p > 0)
    points = np.column_stack([x, y])
    axis = np.linalg.eigh(np.cov(points.T))[1][:, 1]
    angle = np.rad2deg(np.arctan2(-axis[0], axis[1]))
    angle = angle % 180 if angle % 180 < 90 else angle % 180 - 180
    rot = cv.getRotationMatrix2D((0., 0.), angle, 1)
    rot[:, 2] = [45., 85.] - rot[:, :2] @ points.mean(axis=0)
    return cv.warpAffine(p, rot, (90, 170), flags=cv.INTER_LINEAR)


def matrix(left, right, gamma=.25, sigma=1.5, turn=8):
    def signal(a):
        # Compress dynamic range so low-pressure toe contacts also count.
        z = cv.GaussianBlur(center(a) ** gamma, (0, 0), sigma)
        return z / np.linalg.norm(z)

    fixed = [cv.copyMakeBorder(signal(x), 9, 9, 9, 9, cv.BORDER_CONSTANT)
             for x in left]
    mirrored = [signal(y[:, ::-1]) for y in right]
    scores = np.zeros((len(fixed), len(mirrored)))
    for j, image in enumerate(mirrored):
        for angle in range(-turn, turn + 1, 2):
            rot = cv.getRotationMatrix2D((45, 85), angle, 1)
            moving = cv.warpAffine(image, rot, (90, 170), flags=cv.INTER_LINEAR)
            moving /= np.linalg.norm(moving)
            for i, target in enumerate(fixed):
                score = cv.matchTemplate(target, moving, cv.TM_CCORR).max()
                scores[i, j] = max(scores[i, j], float(score))
    return scores


def solve(directory, gamma=.25, sigma=1.5):
    def read(side):
        paths = sorted(directory.glob(side + "??.png"))
        return [cv.imread(str(p), cv.IMREAD_UNCHANGED) for p in paths]

    scores = matrix(read("L"), read("R"), gamma, sigma)
    rows, cols = linear_sum_assignment(-scores)
    best = scores[rows, cols].sum()
    # Every distinct permutation omits at least one winning edge.
    competitors = []
    for i, j in zip(rows, cols):
        restricted = scores.copy()
        restricted[i, j] = -1e6
        competitors.append(restricted[linear_sum_assignment(-restricted)].sum())
    runner_up = max(competitors)
    print(f"gamma={gamma}, sigma={sigma}: {best:.6f} vs {runner_up:.6f}",
          file=sys.stderr)
    assert best > runner_up
    return {f"L{i+1:02d}": f"R{j+1:02d}" for i, j in zip(rows, cols)}


if __name__ == "__main__":
    print(json.dumps(solve(Path(sys.argv[1]))))
