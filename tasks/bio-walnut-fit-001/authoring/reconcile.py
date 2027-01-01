"""Reconcile source measurements with the task. See README for the input path."""
import hashlib
import json
import sys
from pathlib import Path

import cv2 as cv
import numpy as np

here = Path(__file__).resolve().parent
src = json.loads((here/"source.json").read_text(encoding="utf-8"))
assets = here.parent/"environment"/"assets"
recorded = json.loads((here.parent/"tests"/"gt.json").read_text(encoding="utf-8"))
raw = Path(sys.argv[1])
cv.setNumThreads(1)


def sha(path):
    with path.open("rb") as handle:
        digest = hashlib.sha256()
        for part in iter(lambda: handle.read(1048576), b""):
            digest.update(part)
        return digest.hexdigest()


def ellipse(r):
    return cv.getStructuringElement(cv.MORPH_ELLIPSE,(2*r+1,2*r+1))


def expand(x,r):
    return cv.dilate(x.astype("u1"),ellipse(r)) > 0


def large(x,n):
    _, labels, stats, _ = cv.connectedComponentsWithStats(x.astype("u1"))
    return (labels>0) & (stats[:,4][labels]>=n)


def segments(path):
    x = cv.GaussianBlur(cv.imread(str(path),cv.IMREAD_UNCHANGED),(5,5),.94)
    medium = (x>.019) & (x<.051)
    shell = large(x>.051,95)
    seed = cv.erode((medium & ~expand(shell,1)).astype("u1"),ellipse(6))>0
    candidate = large(expand(large(seed,86),7) & medium & ~expand(shell,2),190)
    hull = np.zeros_like(x,"u1")
    cv.fillConvexPoly(hull,cv.convexHull(cv.findNonZero((x>.03).astype("u1"))),1)
    depth = cv.distanceTransform(hull,cv.DIST_L2,3)
    _, labels, stats, _ = cv.connectedComponentsWithStats(candidate.astype("u1"))
    center_dist = np.bincount(labels.ravel(),weights=depth.ravel())/stats[:,4]
    core = (labels>0) & (center_dist[labels]>=35)
    return large((x>.0135) & ~expand(core,3),75) | shell, core


def center(x):
    r, c = np.nonzero(x.any(0))
    return np.array([(c.min()+c.max())//2,(r.min()+r.max())//2])


def split(kernel):
    x0, y0 = center(kernel)
    y, x = np.nonzero(kernel.any(0))
    weights = kernel.sum(0)[y,x]
    trials = []
    # Minimize the mass in the cut, with small balance and offset penalties.
    for angle in range(0,180,2):
        a = np.radians(angle)
        d = (x-x0)*np.cos(a)+(y-y0)*np.sin(a)
        hist = np.bincount(np.clip(np.rint(d)+250,0,500).astype(int),weights=weights,minlength=501)
        acc = np.r_[0,hist.cumsum()]
        b = np.arange(235,266)
        f = (acc[b+6]-acc[b-5])/weights.sum()
        score = f + .34*(acc[b]/weights.sum()-.5)**2 + .002*((b-250)/15)**2
        idx = score.argmin()
        trials.append((score[idx],angle,b[idx]-250))
    _, angle, offset = min(trials)
    a = np.radians(angle)
    row, col = np.indices((501,501))
    cut = (col-x0)*np.cos(a)+(row-y0)*np.sin(a)-offset
    return cut, angle, offset


def matrix(angle):
    c, s = np.cos(np.radians(angle)), np.sin(np.radians(angle))
    return np.array([[c,-s],[s,c]])


def annular_sum(distances, values, bins=179):
    """Accumulate a locally linear radial profile at one-pixel radial intervals."""
    lo = np.floor(distances).astype(int).ravel()
    t = distances.ravel()-lo
    gray = values.ravel().astype(float)
    return (np.bincount(lo, gray*(1.-t), minlength=bins) +
            np.bincount(lo+1, gray*t, minlength=bins))



def radial_record(page):
    # One total per 0.2 mm annulus, with neither angle nor section index retained.
    # Use linear sharing across adjacent radii to avoid empty-bin artifacts.
    axis = np.arange(251, dtype=float) - 125.
    radius = np.hypot(axis[:,None],axis)
    total = np.stack(np.hsplit(page, 3)).sum(0).astype(float)
    curve = np.rint(annular_sum(radius,total) / 16.)
    assert 0 <= curve.min() <= curve.max() < 65536
    return curve.astype("uint16")

def record(path, index):
    wall, core = segments(path)
    v = cv.GaussianBlur(cv.imread(str(path), cv.IMREAD_UNCHANGED), (5,5), .94)
    return (wall, core)[index], v


def render(image, occupied, orientation, origin, turned=False):
    # Sample the same measured material and its support in a single coordinate
    # system. A physical turnover exchanges both the y and the z directions.
    from scipy.ndimage import affine_transform, gaussian_filter
    pixel_map = 2.0 * orientation.T[::-1, ::-1]
    start = origin[::-1] - pixel_map @ np.array([125., 125.])
    def sample(v):
        return affine_transform(gaussian_filter(v.astype("f"), 1.15),
                                pixel_map, offset=start, output_shape=(251, 251),
                                order=3, mode="constant")
    levels = range(2,-1,-1) if turned else range(3)
    row = []
    for level in levels:
        data = sample(image[level] * occupied[level])
        row.append(np.clip(np.rint(3600 * data), 0, 255).astype("uint8"))
    return np.hstack(row)


def check():
    truth = {}
    profiles = {}
    for info in src["files"]:
        n = info["specimen"]
        folder = raw/f"Walnut{n}"/"Reconstructions"
        if not folder.is_dir():
            folder = raw/f"W{n}"/f"Walnut{n}"/"Reconstructions"
        for fn, digest in info["inputs"].items():
            assert sha(folder/fn) == digest
        def planes(pos):
            parts = [record(folder/f"fdk_pos{pos}_{z:06d}.tiff", int(pos==3))
                     for z in (200,250,300)]
            return tuple(map(np.stack, zip(*parts)))
        def compare(view, family, label):
            dest = assets/family/(label+".png")
            expected = cv.imread(str(dest), 0)
            assert expected is not None and expected.shape == view.shape
            assert np.abs(view.astype(int)-expected).max() <= 1, label
            for v in np.hsplit(view,3):
                assert not v[[0,-1]].any() and not v[:,[0,-1]].any()
        (shell, wall), (kernel, tissue) = planes(1), planes(3)
        spin = src["plan"]["clockwise"][n-1]
        compare(render(wall, shell, matrix(spin), center(shell)), "shells", info["shell"])
        # The radial check uses intact position-1 tissue, not the two
        # transformed position-3 fragments shown to the solver.
        intact = np.stack([np.logical_or(*segments(folder/f"fdk_pos1_{z:06d}.tiff"))
                           for z in (200,250,300)])
        profiles[info["shell"]] = radial_record(render(wall, intact, matrix(spin), center(shell)))
        side, angle, _ = split(kernel)
        for sign, label in zip((1,-1), info["pieces"]):
            part = kernel & (side*sign > 4)
            _, y, x = np.nonzero(part)
            origin = np.array([x.mean(), y.mean()])
            turn, phi = src["plan"]["display"][label]
            f = np.diag([1, 1-2*turn])
            display = matrix(phi) @ f @ (sign * matrix(-angle))
            compare(render(tissue, part, display, origin, turn), "pieces", label)
            yaw = (spin + angle + (180 if sign < 0 else 0) - (1-2*turn)*phi) % 360
            yaw = round(yaw, 6) % 360
            assert np.allclose(matrix(yaw) @ f @ display, matrix(spin), atol=1.e-7)
            truth[label] = [info["shell"], turn, yaw]
    expected = cv.imread(str(assets/"profiles.png"), cv.IMREAD_UNCHANGED)
    rays = np.stack([profiles[key] for key in sorted(profiles)])
    assert expected.dtype == np.uint16 and rays.shape == expected.shape == (42,179)
    assert np.abs(rays.astype(int)-expected).max() <= 1
    assert truth == recorded
    print("252 CT sections, 126 triptychs, 42 radial records and 84 parent, face and angle labels agree.")


if __name__ == "__main__":
    check()
