"""Estimate every orientation from shuffled JPEGs. No timestamp or source ID is used."""
from pathlib import Path
import json

import cv2 as cv
import numpy as np
from scipy.fft import rfft, irfft
from scipy.spatial.transform import Rotation

ASSETS = Path(__file__).resolve().parents[1] / "environment" / "assets"
STEP = 0.75
GRID = int(360 / STEP)


def unit(v):
    return v / np.linalg.norm(v, axis=-1, keepdims=True)


def circles(images):
    results = []
    for im in images:
        grey = cv.cvtColor(im, cv.COLOR_BGR2GRAY)
        h = cv.HoughCircles(cv.GaussianBlur(grey, (7, 7), 1.5), cv.HOUGH_GRADIENT,
                            1.35, 90, param1=68, param2=40, minRadius=88, maxRadius=124)
        results.append(h[0, 0] if h is not None else [np.nan] * 3)
    xyr = np.array(results, dtype=float)
    pooled = np.nanmedian(xyr, axis=0)
    if np.nanmax(np.linalg.norm(xyr[:, :2] - pooled[:2], axis=1)) < .15 * pooled[2]:
        xyr[:] = pooled
    if np.any(~np.isfinite(xyr)):
        raise ValueError("Unlocalized moving globe")
    return xyr


def sphere(centre, angle, K, D):
    # The limb rays of a perspective sphere form a small circle on the unit viewing sphere.
    x, y, r = centre
    pixels = np.array([x, y]) + angle * r
    rays = cv.undistortPoints(pixels.reshape(-1, 1, 2), K, D).reshape(-1, 2)
    directions = unit(np.c_[rays, np.ones(len(rays))])
    target = unit(directions.mean(axis=0))
    half = np.mean(np.linalg.norm(np.cross(directions, target), axis=1))
    return target / half


def surface(axis):
    ref = np.array([0., 0., -1.])
    east = unit(np.cross(axis, ref))
    origin = np.cross(east, axis)
    lon, lat = np.meshgrid(np.radians(np.arange(-105., 105., STEP)),
                           np.radians(np.arange(-60., 75., STEP)))
    circle = np.cos(lon[..., None])*origin + np.sin(lon[..., None])*east
    return np.cos(lat[..., None])*circle + np.sin(lat[..., None])*axis


def unwrap(image, position, points, K, D):
    xyz = points + position
    front = -(points * unit(xyz)).sum(axis=-1)
    xy = cv.projectPoints(xyz.reshape(-1, 3), np.zeros(3), np.zeros(3), K, D)[0]
    uv = xy.reshape(*front.shape, 2).astype(np.float32)
    crop = cv.remap(image, uv, None, cv.INTER_LINEAR).astype(np.float32)
    b, g, r = cv.split(crop)
    # Keep sea and land. Suppress the hand, clipped highlights and the foreshortened edge.
    weight = np.clip((front-.16)*4, 0, 1)*np.clip((245.-g)/38., 0., 1.)
    weight *= np.clip((g+15.-r)/24., .025, 1.)
    weight *= np.clip((b+30.-r)/38., .025, 1.)
    features = []
    for color in (g, b-r):
        band = cv.GaussianBlur(color, (0, 0), 1.0) - cv.GaussianBlur(color, (0, 0), 4.0)
        norm = np.sqrt(24. + cv.GaussianBlur(band*band, (0, 0), 6.))
        features.append(weight * np.clip(band/norm, -2., 2.))
    field = np.vstack(features).astype(np.float32)
    return field / (np.sqrt((field*field).sum()) + 1e-8)


def atlas(fields, phase):
    # Accumulate the overlapping bright views at their recovered longitudes.
    extent = round(360/STEP)
    surface_map = np.zeros((fields[0].shape[0], extent), dtype=np.float32)
    visits = np.zeros_like(surface_map)
    for strip, angle in zip(fields, phase):
        columns = (np.arange(strip.shape[1])-round(angle/STEP)) % extent
        surface_map[:, columns] += strip
        visits[:, columns] += np.minimum(1., 4000.*np.abs(strip))
    data = surface_map / np.maximum(4., visits)
    return data / np.linalg.norm(data)


def load_images(assets, K, D, name, take):
    folder = assets / name
    filenames = [folder / f"{name}_start.jpg", *sorted(folder.glob(f"{name}[0-9]*.jpg"))]
    images = [cv.imread(str(f)) for f in filenames]
    dark = np.median(images[0]) < 45
    if dark:
        images = [cv.convertScaleAbs(im, alpha=3.) for im in images]
    xyr = circles(images)
    axis = unit(np.array(take["lower_pole"]))
    normal = unit(np.array(take["table_up"]))
    ring = np.arange(0, 2*np.pi, np.pi / 45)
    radial = np.c_[np.cos(ring), np.sin(ring)]
    positions = np.array([sphere(c, radial, K, D) for c in xyr])
    points = surface(axis)
    fields = np.array([unwrap(im, x, points, K, D) for im, x in zip(images, positions)])
    return [f.stem for f in filenames], images, xyr, positions, fields, axis, normal, dark


def wrap(deg):
    return (deg + 180) % 360 - 180


def argpeak(y):
    j = int(y.argmax())
    a, b, c = y[(np.arange(j-1, j+2) % len(y))]
    d = np.clip(.5*(c-a) / max(2*b-a-c, 1e-8), -.5, .5)
    rival = max(y[np.abs(wrap((np.arange(len(y))-j)*STEP)) > 9])
    return float(wrap((j+d)*STEP)), float(b), float(rival)


def pairwise(fields):
    f = rfft(fields, n=GRID, axis=-1)
    # Correlate every pair, regardless of filename or order.
    rows = []
    for i in range(len(f)-1):
        scores = irfft((f[i].conj() * f[i+1:]).sum(axis=1), n=GRID, axis=-1)
        for j, row in enumerate(scores, i+1):
            shift, score, alt = argpeak(row)
            rows.append((i, j, shift, score, alt))
    return np.asarray(rows)


def circle_fit(edges, n, spectral_only=False):
    # Relative phases form a Hermitian graph. Its leading eigenvector supplies
    # a rotation at every node before robust refinement of the edge residuals.
    i, j = edges[:, :2].astype(int).T
    offset, top, rival = edges[:, 2:].T
    weights = np.maximum(0, top) * np.maximum(0, top-rival)
    conn = np.zeros((n, n), complex)
    conn[j, i] = weights * np.exp(1j*np.radians(offset))
    conn += conn.T.conj()
    d = np.maximum(1e-6, np.abs(conn).sum(axis=1)) ** -.5
    _, v = np.linalg.eigh(d[:, None] * conn * d[None, :])
    phase = np.degrees(np.angle(v[:, -1] / v[0, -1]))
    # Fit a consistent set of relative angles on the circle.
    inc = (np.eye(n)[j] - np.eye(n)[i])[:, 1:]
    def fit(x):
        for width in (12., 6., 3., 1.5):
            for _ in range(4):
                err = wrap(x[j] - x[i] - offset)
                w = np.sqrt(weights / (1 + (err / width)**2))
                x[1:] -= np.linalg.lstsq(w[:, None] * inc, w*err, rcond=None)[0]
        err = wrap(x[j] - x[i] - offset)
        return float(weights @ np.log1p((err / 1.5)**2)), wrap(x)

    spectral = fit(phase)
    if spectral_only:
        return spectral[1]
    # A weak link can put one cluster on the wrong side of the sphere.
    # The strongest spanning tree supplies a second start for the same loss.
    tree = np.full(n, np.nan)
    tree[0] = 0.
    for _ in range(n-1):
        frontier = np.isfinite(tree[i]) ^ np.isfinite(tree[j])
        k = int(np.argmax(np.where(frontier, weights, -1.)))
        if np.isfinite(tree[i[k]]):
            tree[j[k]] = tree[i[k]] + offset[k]
        else:
            tree[i[k]] = tree[j[k]] - offset[k]
    return min(spectral, fit(tree), key=lambda result: result[0])[1]


def align(fields, chart):
    freq = rfft(chart, axis=-1).conj()
    score = irfft((rfft(fields, n=GRID, axis=-1)*freq).sum(axis=1), n=GRID, axis=1)
    return np.array([argpeak(row) for row in score])


def reconstruct(assets=ASSETS, spectral_only=False):
    cv.setNumThreads(1)
    rig = json.loads((assets / "camera.json").read_text())
    K, D = np.array(rig["K"]), np.array(rig["distortion"])
    K[1,2] -= 48
    results = {}
    for name, take in rig["takes"].items():
        keys, images, xyr, pos, fields, axis, normal, dark = load_images(assets, K, D, name, take)
        edges = pairwise(fields)
        phase = circle_fit(edges, len(keys), spectral_only)
        if name == "A":
            chart = atlas(fields, phase)
        corr = align(fields, chart)
        direct = np.r_[0, edges[:len(keys)-1, 2]]
        results[name] = dict(keys=keys, images=images, xyr=xyr, pos=pos, fields=fields,
                             axis=axis, normal=normal, dark=dark, graph=phase, direct=direct,
                             chart=corr, align=wrap(corr[:,0] - corr[0,0]), edges=edges)
    return results, K, D, chart


def vector(axis, phi):
    # Estimate effective longitude relative to the opening axis. Any small
    # out-of-axis change of the stand remains a source of projection error.
    return Rotation.from_rotvec(np.radians(phi)[:, None] * axis).apply([0., 0., 1.])


def answers(frames, mode):
    out = {}
    for take, entry in frames.items():
        method = ("align" if entry["dark"] else "graph") if mode == "joint" else mode
        predicted = vector(entry["axis"], entry[method])
        for key, v in zip(entry["keys"][1:], predicted[1:]):
            out[key] = v.round(9).tolist()
    return out


def recover(assets=ASSETS, mode="joint", step=.75, spectral_only=False):
    global STEP, GRID
    STEP = step
    GRID = round(360. / STEP)
    frames, _, _, _ = reconstruct(assets, spectral_only)
    return answers(frames, mode)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--assets", type=Path, default=ASSETS)
    parser.add_argument("--mode", choices=["direct", "graph", "joint"], default="joint")
    parser.add_argument("--step", type=float, choices=[.625, .75, .9], default=.75)
    parser.add_argument("--spectral-only", action="store_true")
    args = parser.parse_args()
    out = recover(args.assets, args.mode, args.step, args.spectral_only)
    args.output.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
