"""Print controls from the submitted files. Run from the task root."""
import json
import sys
from pathlib import Path

import cv2 as cv
import numpy as np
from scipy.optimize import linear_sum_assignment

root = Path(__file__).resolve().parents[1]
assets = root / "environment" / "assets"
sys.path.insert(0, str(root / "solution"))
gold = json.loads((root / "tests" / "gt.json").read_text(encoding="utf-8"))
cv.setNumThreads(1)
import solver

# Original template from 40f72f7. Restore the former sensor scale and canvas first.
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


def old_images(side, trial, mask):
    bank = solver.observations(assets, side)[0][trial::2]
    ans = []
    for image in bank:
        if side == "R":
            image = image[:, ::-1]
        z = (image>0).astype(np.uint16)*65535 if mask else image.astype(np.uint16)*257
        z = np.pad(z, ((2,2),(2,2)))
        ans.append(np.repeat(np.repeat(z, 9, axis=0), 6, axis=1))
    return ans


def report():
    rows = []
    for binary in (True, False):
        for trial in (0,1):
            left, right = [old_images(s, trial, binary) for s in "LR"]
            for sigma in (1.,1.5,2.):
                scores = matrix(left, right, sigma=sigma)
                pred = solver.assignment(-scores)
                rows.append(["binary" if binary else "pressure", "AB"[trial], sigma,
                             sum(v==gold[k] for k,v in pred.items())])
    return rows


if __name__ == "__main__":
    print(json.dumps(report(), indent=2))
