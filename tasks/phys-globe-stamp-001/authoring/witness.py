"""Visual reconstruction in a longitude chart. The fitting functions read only the released files."""
from pathlib import Path
import json
import sys

import cv2 as cv
import numpy as np
from scipy.fft import rfft, irfft
from scipy.spatial.transform import Rotation

from controls import locate

HERE = Path(__file__).resolve().parent
ASSETS = HERE.parent / "environment" / "assets"
STEP = 0.75
SIZE = 512


def unit(a):
    return a / np.linalg.norm(a, axis=-1, keepdims=True)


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


def pairwise(series):
    spectrum = rfft(series, n=SIZE, axis=-1)
    n = len(spectrum)
    edges = []
    for gap in [1, 2, 4, 6, 9, 12, 16, 24, 36, 48, 72, 96, 108, 120]:
        if gap >= n:
            break
        cross = (spectrum[gap:] * spectrum[:-gap].conj()).sum(axis=1)
        corr = irfft(cross, n=SIZE, axis=1)
        extent = int(min(84, 12*gap)/STEP)
        offsets = np.arange(-extent, extent+1)
        for i, line in enumerate(corr):
            k = offsets[np.argmax(line[offsets])]
            a, b, c = line[[k-1, k, k+1]]
            if b < .075:
                continue
            rival = np.max(line[offsets[np.abs(offsets-k) > 8]])
            weight = float(b * max(.01, b - max(0., rival)))
            offset = k + np.clip(.5*(c-a)/max(1e-5, 2*b-a-c), -.5, .5)
            edges.append([i, i+gap, float(offset*STEP), weight])
    return np.array(edges)


def integrate(edges, n):
    x, y = edges[:, :2].T.astype(int)
    value, weight = edges[:, 2:].T
    direct = np.zeros(n-1)
    direct[x[y-x == 1]] = value[y-x == 1]
    angle = np.r_[0., np.cumsum(direct)]
    # Long links correct drift. A soft loss limits peaks due to the moving hand.
    for scale in [10., 4., 2., 1.]:
        for _ in range(5):
            err = angle[y]-angle[x]-value
            w = weight / (1. + (err / scale)**2)
            mat = np.zeros((n, n))
            np.add.at(mat, (x, x), w)
            np.add.at(mat, (y, y), w)
            np.add.at(mat, (x, y), -w)
            np.add.at(mat, (y, x), -w)
            v = np.bincount(y, w*value, minlength=n) - np.bincount(x, w*value, minlength=n)
            angle[1:] = np.linalg.solve(mat[1:,1:]+1e-9*np.eye(n-1), v[1:])
    return angle


def atlas(fields, phase):
    # Complete a texture strip from a full turn in the brighter take.
    extent = round(360/STEP)
    surface_map = np.zeros((fields[0].shape[0], extent), dtype=np.float32)
    visits = np.zeros_like(surface_map)
    for strip, angle in zip(fields, phase):
        columns = (np.arange(strip.shape[1])-round(angle/STEP)) % extent
        surface_map[:, columns] += strip
        visits[:, columns] += np.minimum(1., 4000.*np.abs(strip))
    data = surface_map / np.maximum(4., visits)
    return data / np.linalg.norm(data)


def localize(ref, fields):
    extent = ref.shape[1]
    base = rfft(ref, axis=1).conj()
    cost = []
    for patch in fields:
        cross = rfft(patch, n=extent, axis=1)*base
        line = irfft(cross.sum(axis=0), n=extent)
        cost.append(line)
    cost = np.array(cost)
    # Find a coherent path even where the hand covers the most distinctive patch.
    limit = round(18./STEP)
    jumps = np.arange(-limit, limit+1)
    prior = np.arange(extent)[:, None] - jumps[None, :]
    score = cost[0]
    back = []
    for row in cost[1:]:
        options = score[prior % extent] - .035*(jumps / limit)**2
        back.append(prior[np.arange(extent), options.argmax(axis=1)] % extent)
        score = row + options.max(axis=1)
    ids = [int(score.argmax())]
    for choices in back[::-1]:
        ids.append(choices[ids[-1]])
    unwrapped = np.degrees(np.unwrap(np.radians(np.array(ids[::-1])*STEP)))
    return unwrapped - unwrapped[0]

def recover(folder=ASSETS, separate=False):
    rig = json.loads((folder / "camera.json").read_text())
    K, D = np.asarray(rig["K"]), np.asarray(rig["distortion"])
    K[1, 2] -= 48
    direction = np.linspace(0, 2*np.pi, 90, endpoint=False)
    radial = np.c_[np.cos(direction), np.sin(direction)]
    output = {}
    for name, take in rig["takes"].items():
        files = sorted((folder / name).glob("*.jpg"))
        ims = [cv.imread(str(f)) for f in files]
        dark = np.median(ims[0]) < 45
        if dark:
            ims = [cv.convertScaleAbs(im, alpha=3) for im in ims]
        circles = locate([cv.cvtColor(im, cv.COLOR_BGR2GRAY) for im in ims])
        if np.ptp(circles[:, 0]) < 20:
            circles[:] = np.median(circles, axis=0)
        axis = unit(np.array(take["lower_pole"]))
        field = surface(axis)
        images = [unwrap(im, sphere(c, radial, K, D), field, K, D)
                  for im, c in zip(ims, circles)]
        if dark and not separate:
            phase = localize(reference, images)
        else:
            edges = pairwise(np.asarray(images))
            phase = integrate(edges, len(ims))
            if name == "A":
                reference = atlas(images, phase)
        for i in range(6, len(ims), 6):
            rotation = Rotation.from_rotvec(axis*np.radians(phase[i]))
            output[f"{name}{i:03}"] = rotation.apply([0., 0., 1.]).round(9).tolist()
    return output


if __name__ == "__main__":
    cv.setNumThreads(1)
    destination = Path(sys.argv[1])
    destination.write_text(json.dumps(recover(separate="--separate" in sys.argv), indent=2)+"\n", encoding="utf-8")
