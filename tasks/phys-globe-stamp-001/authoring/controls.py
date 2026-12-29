"""Track each glimpse using image motion alone, then score the accumulated tracks."""
from pathlib import Path
import json

import cv2 as cv
import numpy as np
from scipy.ndimage import median_filter
from scipy.spatial.transform import Rotation


HERE = Path(__file__).resolve().parent
ASSETS = HERE.parent / "environment" / "assets"
FRONT = np.array([0., 0., -1.])


def locate(images):
    circles = []
    for gray in images:
        found = cv.HoughCircles(cv.GaussianBlur(gray, (7, 7), 1.5), cv.HOUGH_GRADIENT, 1.35, 90,
                                param1=68, param2=40, minRadius=88, maxRadius=124)
        if found is None:
            circles.append([np.nan]*3)
        else:
            circles.append(found[0, 0])
    values = np.array(circles, float)
    for v in values.T:
        good = np.flatnonzero(np.isfinite(v))
        v[:] = np.interp(np.arange(len(v)), good, v[good])
    return median_filter(values, size=(3, 1), mode="nearest")


def lift(points, circle, K, D):
    # Use radius one and the apparent rim to approximate distance to the sphere.
    x, y, r = circle
    norm = cv.undistortPoints(points.reshape(-1, 1, 2), K, D).reshape(-1, 2)
    rays = np.c_[norm, np.ones(len(norm))]
    rays /= np.linalg.norm(rays, axis=1, keepdims=True)
    centre = np.linalg.solve(K, np.array([x, y, 1.]))
    depth = np.hypot(1., K[0, 0]/r)
    position = centre * depth
    position[:2] *= (1.-1./depth**2)
    b = rays @ position
    d = b*b - position @ position + 1
    return rays * (b - np.sqrt(np.maximum(d, 0.)))[:, None] - position


def increment(images, circles, window, axis, K, D):
    direction = np.cross(axis, FRONT)[:2]
    for i, (a, b) in enumerate(zip(images, images[1:])):
        x, y, r = circles[i]
        mask = np.zeros_like(a)
        cv.circle(mask, (round(x), round(y)), round(.82*r), 255, -1)
        p = cv.goodFeaturesToTrack(a, 350, .003, 4, mask=mask).reshape(-1, 2)
        q = p + (circles[i+1, :2] - circles[i, :2]).astype(np.float32)
        kw = dict(winSize=(window, window), maxLevel=3)
        q, ok, _ = cv.calcOpticalFlowPyrLK(a, b, p, q, flags=cv.OPTFLOW_USE_INITIAL_FLOW, **kw)
        rev, valid, _ = cv.calcOpticalFlowPyrLK(b, a, q, None, **kw)
        keep = (ok[:, 0] > 0) & (valid[:, 0] > 0) & (np.linalg.norm(rev-p, axis=1) < 1.5)
        keep &= np.linalg.norm(q - circles[i+1, :2], axis=1) < .90*circles[i+1, 2]
        if not np.any(keep):
            yield 0., 0.
            continue
        p, q = p[keep], q[keep]
        delta = (q-circles[i+1, :2])/circles[i+1, 2] - (p-circles[i, :2])/r
        flat = np.median(delta @ direction) / (direction @ direction)
        u = lift(p, circles[i], K, D)
        v = lift(q, circles[i+1], K, D)
        s = np.cross(u, v) @ axis
        c = (u*v).sum(axis=1) - (u @ axis) * (v @ axis)
        yield flat, np.median(np.arctan2(s, c))


def track():
    rig = json.loads((ASSETS / "camera.json").read_text())
    K, D = np.asarray(rig["K"]), np.asarray(rig["distortion"])
    K[1, 2] -= 48
    predictions = {}
    for take, meta in rig["takes"].items():
        axis = np.array(meta["lower_pole"])
        axis /= np.linalg.norm(axis)
        ims = [cv.imread(str(p), 0) for p in sorted((ASSETS/take).glob("*.jpg"))]
        if np.median(ims[0]) < 45:
            ims = [cv.convertScaleAbs(im, alpha=3) for im in ims]
        circles = locate(ims)
        for window in (13, 21, 31):
            motion = np.asarray(list(increment(ims, circles, window, axis, K, D)))
            for j, kind in enumerate(("median-flow", "sphere-phase")):
                values = predictions.setdefault(f"{kind}-{window}", {})
                spin = np.cumsum(motion[:, j])
                for i in range(6, len(ims), 6):
                    unit = Rotation.from_rotvec(axis * spin[i-1]).apply(-FRONT)
                    values[f"{take}{i:03}"] = unit
    return predictions


def score(predictions):
    truth = json.loads((HERE.parent / "tests" / "gt.json").read_text())
    numbers = {}
    for tag, values in predictions.items():
        assert values.keys() == truth.keys()
        err = np.array([np.degrees(np.arccos(np.clip(np.dot(values[k], v), -1., 1.)))
                        for k, v in truth.items()])
        hit = int(np.count_nonzero(err <= 8.))
        rms = np.sqrt(np.mean(err**2))
        numbers[tag] = dict(correct=hit, total=len(err), max_deg=round(float(err.max()), 3),
                            rms_deg=round(float(rms), 3), reward=int(hit == len(err) and rms <= 4.))
    return numbers


if __name__ == "__main__":
    cv.setNumThreads(1)
    print(json.dumps(score(track()), indent=2))
