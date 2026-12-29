"""Match each burst to the continuous inertial series without a list of candidate cuts."""
from pathlib import Path
from itertools import permutations, combinations
import json
import os

import cv2 as cv
import numpy as np
from scipy.spatial.transform import Rotation

cv.setNumThreads(1)
PAIRS = tuple(combinations(range(4), 2))
STRINGS = [s[:k] + "-" + s[k:] for s in map("".join, permutations("ABCD"))
           for k in (1, 2, 3)]
SLOTS = np.array([[s.index(c) for c in "ABCD"] for s in STRINGS])
# For A to B, ..., C to D, use the signed frame separation and the earlier slot.
STEPS = SLOTS[:, [b for a, b in PAIRS]] - SLOTS[:, [a for a, b in PAIRS]]
EARLY = np.minimum(SLOTS[:, [a for a, b in PAIRS]], SLOTS[:, [b for a, b in PAIRS]])


class Recording:
    def __init__(self, root):
        spec = json.loads((root / "camera.json").read_text())
        self.K = np.array(spec["K"])
        self.wc = np.array(spec["wc"])
        self.gamma = spec["lgamma"]
        self.readout = spec["readout"] * 1000
        self.period = 1000 / spec["fps"]
        self.names, self.frames, self.ticks, starts, angular = [], [], [], [], []
        for name, n in spec["frame_counts"].items():
            raw = np.loadtxt(root / (name + ".csv"), delimiter=",", skiprows=1)
            assert np.all(np.diff(raw[:, 0]) == 1)
            starts.extend(range(len(self.frames), len(self.frames) + n - 4))
            self.names.extend([name] * n)
            self.frames.extend(range(n))
            self.ticks.extend(np.arange(n) * self.period - raw[0, 0] + sum(map(len, angular)))
            # Propagate orientation with gyro samples at the trapezoid midpoints.
            increments = Rotation.from_rotvec((raw[1:, 1:] + raw[:-1, 1:]) * .0005).as_matrix()
            R = np.empty((len(raw), 3, 3))
            R[0] = np.eye(3)
            for i, step in enumerate(increments):
                R[i + 1] = R[i] @ step
            angular.append(R)
        self.starts = np.array(starts)
        self.ticks = np.array(self.ticks)
        self.rotation = np.concatenate(angular)
        self.names = np.array(self.names)
        self.frames = np.array(self.frames)

    def rays(self, pixels):
        q = (pixels - self.K[:2, 2]) / np.diag(self.K)[:2] - self.wc
        r = np.maximum(1.e-12, np.linalg.norm(q, axis=1, keepdims=True))
        xy = self.wc + q * np.tan(self.gamma * r) / (2 * r * np.tan(self.gamma / 2))
        w = np.c_[xy, np.ones(len(xy))]
        return w / np.linalg.norm(w, axis=1, keepdims=True)

    def vectors(self, frame, rows, rays, delay, rolling):
        base = self.ticks[frame, None] + delay
        exposure = self.readout * ((rows + .5) / 1080 if rolling else .5)
        at = base + exposure
        i = at.astype(int)
        t = (at - i)[..., None]
        # Interpolate rotated rays over the bracketing millisecond.
        u = np.einsum("bnij,nj->bni", self.rotation[i], rays)
        v = np.einsum("bnij,nj->bni", self.rotation[i + 1], rays)
        return u + (v - u) * t


def tracks(a, b, win=21, points=450):
    x = cv.goodFeaturesToTrack(a, points, .003, 9, blockSize=5)
    opts = dict(winSize=(win, win), maxLevel=3, criteria=(3, 25, .01))
    y, good, _ = cv.calcOpticalFlowPyrLK(a, b, x, None, **opts)
    z, back, _ = cv.calcOpticalFlowPyrLK(b, a, y, None, **opts)
    keep = (good & back).ravel().astype(bool) & (np.linalg.norm(z - x, axis=2).ravel() < .8)
    match = np.c_[x[:, 0], y[:, 0]][keep]
    return (match[np.argsort(match[:, 1])] + .5) * (1920 / a.shape[1]) - .5


def sample(x, count):
    ix = np.linspace(0, len(x) - 1, min(len(x), count)).round().astype(int)
    return x[ix]


def rotation_table(rec, delay, rolling, bins=12):
    # Equally spaced exposure knots, including both sides of each frame.
    t = rec.ticks[:, None] + delay + rec.readout * (
        np.linspace(0, 1, bins + 1) if rolling else np.full(bins + 1, .5))
    i = t.astype(int)
    R = rec.rotation[i] + (rec.rotation[i + 1] - rec.rotation[i]) * (t-i)[..., None, None]
    ref = R[:, bins // 2]
    table = []
    for step in range(5):
        # Components in the coordinate system of the first frame's central row.
        rel = np.swapaxes(ref, 1, 2)[:, None] @ np.roll(R, -step, axis=0)
        v = Rotation.from_matrix(rel.reshape(-1, 3, 3)).as_rotvec()
        table.append(v.reshape(len(R), bins + 1, 3))
    return np.float32(table)


def approximate(rec, table, data, count=25, mode="free"):
    # A fast first-order angular residual for every time, order and dropped slot.
    first = rec.starts
    total = np.zeros((len(STRINGS), len(first)), np.float32)
    for p, matches in enumerate(data):
        x = sample(matches, count)
        a, b = rec.rays(x[:, :2]), rec.rays(x[:, 2:])
        m = (a + b) * .5
        m = np.float32(m / np.linalg.norm(m, axis=1, keepdims=True))
        d = np.float32(b - a)
        # Interpolate the rotation log at each feature's row.
        def at(step, rows):
            v = np.clip((rows+.5) / 1080 * (table.shape[2]-1), 0, table.shape[2]-1.001)
            k = v.astype(int)
            bank = table[step]
            return bank[:, k] + (bank[:, k+1] - bank[:, k]) * np.float32(v-k)[None, :, None]
        A, B = at(0, x[:, 1]), at(0, x[:, 3])
        for step in range(1, 5):
            for sign in [1, -1]:
                if sign == 1:
                    turn = at(step, x[:, 3]) - A
                else:
                    turn = B - at(step, x[:, 1])
                residual = (d - np.cross(m, turn)) * 870
                loss = np.einsum("bni,bni->bn", residual, residual)
                if mode == "rotation":
                    score = np.log1p(loss).mean(1)
                else:
                    planes = np.cross(m, residual)
                    w = 1 / (4 + loss)
                    cov = planes.transpose(0, 2, 1) @ (w[..., None] * planes)
                    direction = np.linalg.eigh(cov)[1][:, None, :, 0]
                    scale = np.maximum(.032, 1 - inner(m, direction)**2)
                    side = inner(planes, direction)**2 / scale
                    score = (np.log1p(side) + .1 * np.log1p(loss)).mean(1)
                for k in np.flatnonzero(STEPS[:, p] == sign * step):
                    total[k] += score[first + EARLY[k, p]]
    return total


def inner(a, b):
    return np.einsum("...i,...i->...", a, b)


def parallax(u, v, axis=None, iterations=4):
    """Fit one translation direction per pair, with positive scene depths."""
    m = u + v
    m /= np.linalg.norm(m, axis=2, keepdims=True)
    displacement = (v - u) * 870
    size = inner(displacement, displacement)
    # Rays to a static feature and the line between optical centres lie in one plane.
    n = np.cross(m, displacement)
    if axis is None:
        weights = 1.0 / (4 + size)
        for _ in range(iterations):
            cov = np.swapaxes(n, 1, 2) @ (weights[..., None] * n)
            t = np.linalg.eigh(cov)[1][:, None, :, 0]
            spread = np.maximum(.03, 1 - inner(m, t)**2)
            lateral = inner(n, t)**2 / spread
            weights = 1.0 / (spread * (1.5 + lateral))
        # Choose the sign from all tracks without assuming forward travel.
        along = inner(displacement, t) / np.sqrt(spread)
        along *= np.where(np.median(along, axis=1)[:, None] < 0, -1., 1.)
    else:
        t = axis[:, None, :]
        spread = np.maximum(.0001, 1 - inner(m, t)**2)
        lateral = inner(n, t)**2 / spread
        along = inner(displacement, t) / np.sqrt(spread)
    penalty = lateral + np.minimum(along, 0)**2
    return np.log1p(penalty).mean(1), np.log1p(size).mean(1)


def exact(rec, data, orders, starts, count=150, delay=0, rolling=True, method="free"):
    slots = SLOTS[orders] + starts[:, None]
    score = np.zeros(len(orders))
    for (i, j), tracks_ in zip(PAIRS, data):
        x = sample(tracks_, count)
        a, b = rec.rays(x[:, :2]), rec.rays(x[:, 2:])
        A, B = slots[:, i], slots[:, j]
        u = rec.vectors(A, x[:, 1], a, delay, rolling)
        v = rec.vectors(B, x[:, 3], b, delay, rolling)
        if method == "rotation":
            d = (v-u)*870
            score += np.log1p(inner(d, d)).mean(1)
        elif method == "forward":
            t = -rec.rotation[(rec.ticks[A] + delay + rec.readout / 2).astype(int), :, 2]
            t *= np.sign(B - A)[:, None]
            transverse, full = parallax(u, v, t)
            score += transverse + .33 * full
        else:
            transverse, full = parallax(u, v)
            score += transverse + .09 * full
    return score


def shortlist(rec, initial, limit):
    best = np.argpartition(initial.ravel(), limit)[:limit]
    order, times = np.unravel_index(best, initial.shape)
    return order, rec.starts[times]


def joint(rec, data, orders, starts, count=150, delay=0, rolling=True):
    slots = SLOTS[orders] + starts[:, None]
    U, V = [], []
    pairscore = []
    for (i, j), path in zip(PAIRS, data):
        x = sample(path, count)
        a, b = rec.rays(x[:, :2]), rec.rays(x[:, 2:])
        A, B = slots[:, i], slots[:, j]
        u = rec.vectors(A, x[:, 1], a, delay, rolling)
        v = rec.vectors(B, x[:, 3], b, delay, rolling)
        left = np.where((A < B)[:, None, None], u, v)
        right = np.where((A < B)[:, None, None], v, u)
        U.append(left)
        V.append(right)
        side, total = parallax(left, right)
        pairscore.append(side + .09*total)
    lateral, radial = parallax(np.concatenate(U, axis=1), np.concatenate(V, axis=1))
    return np.array([np.mean(pairscore, axis=0), lateral, radial]) * 6

def match(rec, table, data, delay=0, rolling=True, method="joint", limit=180, count=150):
    screen = "free" if method in ("joint", "pair") else "rotation"
    initial = approximate(rec, table, data, mode=screen)
    order, starts = shortlist(rec, initial, limit)
    if method in ("joint", "pair"):
        pair, lateral, magnitude = joint(rec, data, order, starts, count, delay, rolling)
        # A common translation direction is a soft constraint over the short burst.
        loss = pair if method == "pair" else .5 * (pair + lateral + .09 * magnitude)
    else:
        loss = exact(rec, data, order, starts, count=count, delay=delay, rolling=rolling, method=method)
    rank = np.argsort(loss)
    return [(str(rec.names[starts[k]]), int(rec.frames[starts[k]]), STRINGS[order[k]],
             float(loss[k])) for k in rank]


def allocate(candidates):
    """Enforce that different photographs cannot occupy the very same video frame."""
    # Search collisions in the independent minima. Any feasible solution must drop
    # at least one of two conflicting placements. Branch on this binary choice.
    import heapq
    ids = sorted(candidates)
    lists = [candidates[p] for p in ids]
    queue = [(sum(xs[0][3] for xs in lists), (0,) * len(ids))]
    seen = set()
    while queue:
        score, state = heapq.heappop(queue)
        if state in seen:
            continue
        seen.add(state)
        occupied = {}
        clash = None
        for j, k in enumerate(state):
            track, first, slots, _ = lists[j][k]
            for i, symbol in enumerate(slots):
                if symbol == "-":
                    continue
                frame = track, first + i
                if frame in occupied:
                    clash = occupied[frame], j
                    break
                occupied[frame] = j
            if clash is not None:
                break
        if clash is None:
            return {p: list(lists[j][state[j]][:3]) for j, p in enumerate(ids)}, score
        for j in clash:
            pick = list(state)
            pick[j] += 1
            if pick[j] < len(lists[j]):
                cost = score + lists[j][pick[j]][3] - lists[j][state[j]][3]
                heapq.heappush(queue, (cost, tuple(pick)))
    raise ValueError("No compatible timing among the retained candidates")


def photos(root, pid, win=21):
    images = [cv.imread(str(root / "burst" / f"{pid}_{letter}.jpg"), 0) for letter in "ABCD"]
    return [tracks(images[i], images[j], win=win) for i, j in PAIRS]


def solve(root, delay=0, rolling=True, win=21, method="joint", count=150, limit=180):
    from concurrent.futures import ThreadPoolExecutor
    rec = Recording(root)
    table = rotation_table(rec, delay, rolling)

    def process(path):
        pid = path.stem.split("_")[0]
        matches = photos(root, pid, win=win)
        return pid, match(rec, table, matches, delay, rolling, method, limit, count)

    with ThreadPoolExecutor(max_workers=4) as pool:
        candidates = dict(pool.map(process, sorted((root / "burst").glob("*_A.jpg"))))
    return allocate(candidates)[0]


if __name__ == "__main__":
    root = Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace"))
    (root / "answer.json").write_text(json.dumps(solve(root), sort_keys=True) + "\n", encoding="utf-8")
