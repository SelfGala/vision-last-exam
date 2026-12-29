"""Combine plantar contact geometry with the timing of the load transfer."""
import json
import sys
from pathlib import Path

import cv2 as cv
import numpy as np
from scipy.optimize import linear_sum_assignment
from scipy.spatial.distance import cdist

cv.setNumThreads(1)


def observations(folder, side):
    footprints, loads = [], []
    for path in sorted(folder.glob(side + "??_?.png")):
        sheet = cv.imread(str(path), cv.IMREAD_UNCHANGED)
        frames = sheet[::3, ::2].reshape(4, 44, 11, 32).transpose(0, 2, 1, 3).reshape(44, 44, 32)
        peak = frames.max(0)
        footprints.append(peak if side == "L" else peak[:, ::-1])
        load = frames.sum((1, 2), dtype=float)
        loads.append(load / load.max())
    return np.array(footprints), np.array(loads).reshape(-1, 2, 44)


def align(peak, gamma, sigma):
    # Use square pixels before measuring the long axis. Keep the measured foot length.
    x = np.repeat(np.repeat(peak, 3, 0), 2, 1)
    row, col = np.nonzero(x)
    xy = np.stack([col, row], 1)
    axis = np.linalg.eigh(np.cov(xy.T))[1][:, 1]
    axis *= np.sign(axis[1])
    angle = np.degrees(np.arctan2(-axis[0], axis[1]))
    rot = cv.getRotationMatrix2D((0, 0), angle, 1)
    rot[:, 2] = [40, 74] - rot[:, :2] @ xy.mean(0)
    image = cv.warpAffine(x.astype(np.float32), rot, (80, 148))
    image = (image > 0).astype(np.float32) if gamma == 0 else image ** gamma
    image = cv.GaussianBlur(image, (0, 0), sigma)
    return image / np.linalg.norm(image)


def templates(left, right, gamma=.25, sigma=1.5):
    # Spatial control. Keep the four trial combinations so a missed heel need not dominate.
    fixed = [cv.copyMakeBorder(align(x, gamma, sigma), 9, 9, 9, 9, cv.BORDER_CONSTANT)
             for x in left]
    scores = np.zeros((len(left), len(right)))
    for j, image in enumerate(right):
        y = align(image, gamma, sigma)
        for angle in range(-8, 9, 2):
            mat = cv.getRotationMatrix2D((40, 74), angle, 1.)
            v = cv.warpAffine(y, mat, (80, 148))
            v /= np.linalg.norm(v)
            sim = [cv.matchTemplate(ref, v, cv.TM_CCORR).max() for ref in fixed]
            scores[:, j] = np.maximum(scores[:, j], sim)
    return (1 - scores).reshape(len(left)//2, 2, len(right)//2, 2).transpose(1, 3, 0, 2)


def normalize(cost):
    return cost / np.median(cost)


def terms(cubes, left, right):
    # Independent scales preclude comparing absolute peak pressure. Compare the time course
    # of the fraction of peak force on the plate. Keep the clock in ms, including lift-off.
    shape = normalize(normalize_each(cubes).min((0, 1)))
    force = normalize(cdist(left.mean(1), right.mean(1), "sqeuclidean"))
    return shape, force


def normalize_each(cubes):
    return cubes / np.median(cubes, axis=(2, 3), keepdims=True)


def assignment(cost):
    i, j = linear_sum_assignment(cost)
    return {f"L{a+1:02d}": f"R{b+1:02d}" for a, b in zip(i, j)}


def solve(folder):
    left, loads_l = observations(folder, "L")
    right, loads_r = observations(folder, "R")
    shape, force = terms(templates(left, right), loads_l, loads_r)
    return assignment(shape + .35 * force)


if __name__ == "__main__":
    print(json.dumps(solve(Path(sys.argv[1]))))
