"""Match six views of each walker using the supplied pressure sheets alone."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import sys

import cv2 as cv
import numpy as np
from scipy.spatial.distance import cdist

from cycles import PAIRS, solve

cv.setNumThreads(1)
BANKS = ("LA", "LB", "LF", "RA", "RB", "RF")
SAME_PACE = np.array([(i % 3 == 2) == (j % 3 == 2) for i, j in PAIRS])


def series(folder):
    groups = []
    for prefix in BANKS:
        steps = []
        for idx in range(1, 56):
            name = folder / f"{prefix}{idx:02d}.png"
            sheet = cv.imread(str(name), cv.IMREAD_UNCHANGED)
            cells = sheet[::3, ::2].reshape(4, 44, 11, 32)
            x = cells.transpose(0, 2, 1, 3).reshape(44, 44, 32)
            steps.append(x[:, :, ::-1] if prefix[0] == "R" else x)
        groups.append(np.array(steps))
    return groups


# Registration and template search held fixed from the previous two-set task.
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
    return 1 - scores


def scale(cost):
    return cost / max(float(np.median(cost)), 1.e-10)


def geometry(steps, sigma=1.5, gamma=.25):
    peaks = [bank.max(axis=1) for bank in steps]

    def register(edge):
        i, j = edge
        return scale(templates(peaks[i], peaks[j], gamma=gamma, sigma=sigma))

    with ThreadPoolExecutor(max_workers=4) as pool:
        return np.array(list(pool.map(register, PAIRS)))


def distances(features):
    return np.stack([scale(cdist(features[i], features[j], "sqeuclidean"))
                     for i, j in PAIRS])


def loading(steps, width=.035):
    """Relative load on the recording clock and on a cumulative-impulse clock.
    Resolve the spatial spread of load along the heel-to-forefoot direction.
    """
    y, x = np.indices((44, 32))
    positions = np.column_stack([x.ravel()*5.08, (43-y.ravel())*7.62])
    grid = np.linspace(.015, .985, 32)
    p = steps.reshape(len(steps), 44, -1).astype(float)
    total = p.sum(2)
    force = total / total.max(1, keepdims=True)
    u = (np.cumsum(force, axis=1) - .5*force) / force.sum(1, keepdims=True)
    # Integrate on the impulse axis. An unloaded frame contributes zero.
    w = np.exp(-.5*((grid[None, :, None]-u[:, None, :])/width)**2)
    w *= force[:, None, :]
    w /= w.sum(2, keepdims=True)
    relative = (w @ force[..., None])[:, :, 0]
    fields = w @ (p / np.maximum(total[..., None], 1.))
    cop = fields @ positions
    heel = cop[:, 1:4].mean(1)
    forefoot = cop[:, 20:25].mean(1)
    axis = forefoot-heel
    axis /= np.linalg.norm(axis, axis=1, keepdims=True)
    projection = ((positions[None]-heel[:, None]) @ axis[..., None])
    mean = fields @ projection
    variance = fields @ (projection**2) - mean**2
    spread = np.sqrt(np.maximum(variance[:, :, 0], 0))
    return force, relative, spread


def dynamics(steps):
    force, impulse, spread = zip(*(loading(z) for z in steps))
    # Compare heel-to-forefoot dispersion only within the same pace class.
    return distances(force), distances(impulse), distances(spread)*SAME_PACE[:, None, None]


def answer(group):
    return {f"LA{row[0]+1:02d}": [f"{tag}{idx+1:02d}" for tag, idx in zip(BANKS[1:], row[1:])]
            for row in group}


if __name__ == "__main__":
    banks = series(Path(sys.argv[1]))
    shape = geometry(banks)
    time, impulse, spread = dynamics(banks)
    matches, _ = solve(shape + .20*(time + impulse) + .15*spread)
    print(json.dumps(answer(matches)))
