"""Recover an internal straight probe span directly from the 24 radiographs."""
import json
import os
from pathlib import Path

import cv2 as cv
import numpy as np
from scipy import ndimage as ndi
from scipy.spatial.distance import cdist

PITCH = .228093852
ANGLES = range(0, 360, 15)
# Twice the native grid interval on every axis. Z runs upward here.
GRID = (np.arange(0, 380, 2), np.arange(1, 478, 2), np.arange(1, 478, 2))


def photographs(root):
    a = np.stack([cv.imread(str(root / f"xray_{k:03}.png"), -1) for k in ANGLES])
    return a.astype("f") / 40000 - .1


def reconstruct(a, blur=1.65, cone=True):
    """Band-limited ramp and circular cone-beam backprojection, in native voxel units."""
    f = 3669.786
    freq = np.fft.rfftfreq(1024)
    filt = freq * np.exp(-.5 * (2*np.pi*blur*freq)**2)
    rows = np.fft.irfft(np.fft.rfft(a, 1024, axis=-1)*filt, 1024, axis=-1)
    rows = rows[:, :, :a.shape[2]].astype("f")
    z, y, x = GRID
    xy = np.stack(np.meshgrid(x - 238.5, y - 238.5), 0).reshape(2, -1).astype("f")
    v = np.zeros((len(z), len(y), len(x)), "f")
    for image, theta in zip(rows, np.deg2rad(list(ANGLES))):
        c, s = np.cos(theta), np.sin(theta)
        transform = np.array([[c, s], [-s, c]], "f")
        u, w = (transform @ xy).reshape(2, len(y), len(x))
        m = f / (f + w) if cone else np.ones_like(w)
        col = np.tile((u*m + 238.).astype("f"), (24, 1))
        for i in range(0, len(z), 24):
            slab = z[i:i+24]
            yn = np.float32(189.5 - slab)[:, None, None]
            row = (yn*m + 189.5).reshape(-1, len(x)).astype("f")
            back = cv.remap(image, col[:len(row)], row, cv.INTER_LINEAR,
                            borderMode=cv.BORDER_REPLICATE)
            v[i:i+24] += back.reshape(len(slab), *u.shape) * m*m
    return v*np.pi/len(rows)


def envelope(v):
    """Use the curved rind to discard exterior air and the holder."""
    vol = ndi.gaussian_filter(v, [.65, .64, .64])
    solid = ndi.binary_closing(vol > .0038, iterations=2)
    hull = np.zeros_like(solid, dtype=np.uint8)
    for section, mask in zip(solid, hull):
        contours, _ = cv.findContours(section.astype("u1"), cv.RETR_EXTERNAL,
                                      cv.CHAIN_APPROX_SIMPLE)
        if contours:
            rim = max(contours, key=cv.contourArea)
            if cv.contourArea(rim) > 100:
                cv.fillConvexPoly(mask, cv.convexHull(rim), 1)
    inside = np.stack([cv.erode(s, np.ones((7, 7), "u1")) for s in hull])
    return vol, inside.astype(bool)


def distance(vol, interior, boundary=.005):
    air = interior & (vol < boundary)
    # Each grid step spans two voxels. Allow a half step for the boundary.
    return 2*ndi.distance_transform_edt(air) - 1


def straight(field, a, b, radius):
    """Early exit on bent pockets. Test dyadic midpoints before their neighbours."""
    keep = np.arange(len(a))
    for k in sorted(range(1, 512), key=lambda j: -(j & -j)):
        if not len(keep):
            break
        p = a[keep] + (b[keep]-a[keep]) * (k/512)
        clearance = ndi.map_coordinates(field, p.T, order=1)
        keep = keep[clearance >= radius]
    return keep


def pair_search(field):
    radius = 1/PITCH
    components, _ = ndi.label(field >= radius, np.ones((3, 3, 3), bool))
    size = np.bincount(components.ravel())
    best = 0.
    pair = None
    for k in np.argsort(-size[1:]) + 1:
        if size[k] < 2:
            continue
        points = np.argwhere(components == k).astype(float)
        if np.linalg.norm(np.ptp(points, 0)) <= best:
            continue
        for start in range(0, len(points), 96):
            x, y = points[start:start+96], points[start:]
            d = cdist(x, y)
            i, j = np.where(np.triu(d > best, 1))
            for lo in range(0, len(i), 50000):
                a, b = i[lo:lo+50000], j[lo:lo+50000]
                use = d[a, b] > best
                a, b = a[use], b[use]
                keep = straight(field, x[a], y[b], radius)
                if len(keep):
                    pick = keep[np.argmax(d[a[keep], b[keep]])]
                    best = d[a[pick], b[pick]]
                    pair = np.stack((x[a[pick]], y[b[pick]]))
    if pair is None:
        raise ValueError("No internal segment recovered")
    return from_grid(pair)


def from_grid(pair):
    xyz = (pair[:, ::-1]*2 + [axis[0] for axis in GRID[::-1]]).astype(int)
    xyz[:, 2] = 379 - xyz[:, 2]
    return {"probe": xyz.tolist()}


def solve(root):
    volume = reconstruct(photographs(root))
    return pair_search(distance(*envelope(volume)))


if __name__ == "__main__":
    path = Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace"))
    (path / "answer.json").write_text(json.dumps(solve(path)) + "\n", encoding="utf-8")
