"""Local descriptors and a calibrated spherical rotation model on unordered images."""
import cv2 as cv
import numpy as np


def features(images, xyr, positions, K, D):
    # Give the comparator the same fitted globe silhouettes and a contrast boost.
    detector = cv.SIFT_create(nfeatures=800, contrastThreshold=.015)
    clahe = cv.createCLAHE(clipLimit=2., tileGridSize=(8, 8))
    desc = []
    rays = []
    for im, (x, y, radius), centre in zip(images, xyr, positions):
        grey = clahe.apply(cv.cvtColor(im, cv.COLOR_BGR2GRAY))
        mask = np.zeros_like(grey)
        cv.circle(mask, (round(x), round(y)), round(.91*radius), 255, -1)
        kp, d = detector.detectAndCompute(grey, mask)
        uv = np.array([k.pt for k in kp], dtype=float)
        pts = cv.undistortPoints(uv.reshape(-1, 1, 2), K, D).reshape(-1, 2)
        dirs = np.c_[pts, np.ones(len(uv))]
        dirs /= np.linalg.norm(dirs, axis=1)[:, None]
        b = dirs @ centre
        disc = b*b - (centre @ centre) + 1
        keep = disc > 0
        vectors = dirs[keep] * (b[keep] - np.sqrt(disc[keep]))[:, None] - centre
        rays.append(vectors)
        desc.append(d[keep])
    return rays, desc


def rigid(a, b):
    u, _, vt = np.linalg.svd(np.swapaxes(a, -1, -2) @ b)
    rot = vt.swapaxes(-2, -1) @ u.swapaxes(-2, -1)
    vt[..., -1, :] *= np.linalg.det(rot)[..., None]
    return vt.swapaxes(-2, -1) @ u.swapaxes(-2, -1)


def consensus(a, b, rng):
    if len(a) < 3:
        return None
    trials = min(96, len(a) * 5)
    ids = rng.random((trials, len(a))).argsort(axis=1)[:, :3]
    R = rigid(a[ids], b[ids])
    fit = a @ R.swapaxes(-2, -1)
    chi = np.sum((fit - b) ** 2, axis=-1)
    # 0.05 of a unit sphere radius is about five pixels at this resolution.
    weight = np.maximum(0., 1. - chi / .05**2)
    best = np.argmax(weight.sum(axis=1))
    ok = chi[best] < .05**2
    if ok.sum() < 3:
        return None
    return float(weight[best].sum()), rigid(a[ok], b[ok])


def fit_all(entry, K, D):
    rays, desc = features(entry["images"], entry["xyr"], entry["pos"], K, D)
    matcher = cv.BFMatcher(cv.NORM_L2)
    rng = np.random.default_rng(17)
    networks = {cut: [] for cut in (.65, .75, .85)}
    for i in range(len(desc)):
        for j in range(i+1, len(desc)):
            matches = matcher.knnMatch(desc[i], desc[j], k=2)
            for cut, edges in networks.items():
                keep = [m for m, other in matches if m.distance < cut * other.distance]
                if len(keep) < 3:
                    continue
                a = rays[i][[m.queryIdx for m in keep]]
                b = rays[j][[m.trainIdx for m in keep]]
                found = consensus(a, b, rng)
                if found is not None:
                    weight, rot = found
                    edges.append((weight, i, j, rot))
    return networks


def paths(keys, edges, compose):
    remaining = sorted(edges, key=lambda e: -e[0])
    absolute = {0: np.eye(3)}
    while remaining:
        for pos, (_, i, j, rot) in enumerate(remaining):
            if (i in absolute) != (j in absolute) and (compose or i == 0):
                if i in absolute:
                    absolute[j] = rot @ absolute[i]
                else:
                    absolute[i] = rot.T @ absolute[j]
                remaining.pop(pos)
                break
        else:
            break
    return {key: (absolute.get(i, np.eye(3)) @ [0., 0., 1.]).tolist()
            for i, key in enumerate(keys) if i}, len(keys)-len(absolute)


def controls(frames, K, D):
    runs, missing = {}, {}
    for take in frames.values():
        for cut, edges in fit_all(take, K, D).items():
            for label in ["direct", "tree"]:
                out, count = paths(take["keys"], edges, label == "tree")
                name = f"sift-{label}-{cut:.2f}"
                runs.setdefault(name, {}).update(out)
                missing[name] = missing.get(name, 0) + count
    return runs, missing
