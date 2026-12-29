"""Fit the same eight cylinders to both cameras and simulate the surface sampling."""
from pathlib import Path
import json
import sys

import cv2 as cv
import numpy as np
from scipy.optimize import least_squares
from scipy.ndimage import map_coordinates, median_filter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "solution"))
from compute import fit_camera, on_plane, project, rim_center, strike


def rim_axes(cameras, marks):
    p, q, s, t, top = [rim_center(cameras, pair) for pair in marks["raised"]]
    fixed = [(p, q), (s, t), (top * [1., 1., 0.], top)]
    for ends in marks["floor"]:
        fixed.append(tuple(on_plane(cameras[k], uv, 9.) for k, uv in ends))
    return fixed


def profile(pose):
    x, y, z, angle, tilt = pose
    a, b = np.radians([angle, tilt])
    axis = np.array([np.cos(a)*np.cos(b), np.sin(a)*np.cos(b), np.sin(b)])
    centre = np.array([x, y, z])
    return centre, axis, np.array([-np.sin(a), np.cos(a), 0.])


def outline(pose, camera):
    centre, axis, lateral = profile(pose)
    radial = np.cross(axis, lateral)
    th = 2*np.pi*np.arange(96)[:, None]/96
    circle = np.cos(th)*lateral + np.sin(th)*radial
    # Both bevels share the 0.9 mm radius of the original reconstruction.
    phi = np.linspace(0., np.pi/2, 6)[:, None, None]
    ring = (8.1 + 0.9*np.sin(phi))*circle
    d = (11.6 + 0.9*np.cos(phi))*axis
    v = np.vstack([ring+d, ring-d]).reshape(-1, 3)
    return project(camera, v + centre)


def samples(hull):
    # Nearest image edge along each outward normal. Sample by arc length.
    ring = cv.convexHull(hull.astype(np.float32)).reshape(-1, 2).astype(float)
    ring = np.vstack([ring, ring[:1]])
    length = np.r_[0., np.cumsum(np.linalg.norm(np.diff(ring, axis=0), axis=1))]
    s = np.arange(128)*length[-1]/128
    pts = np.column_stack([np.interp(s, length, col) for col in ring.T])
    n = np.roll(pts, -1, axis=0) - np.roll(pts, 1, axis=0)
    n = np.column_stack((n[:, 1], -n[:, 0]))
    return pts, n / np.linalg.norm(n, axis=1, keepdims=True)


def refine(images, cameras, axes):
    gradients = []
    for im in images:
        gray = cv.GaussianBlur(cv.cvtColor(im, cv.COLOR_BGR2GRAY).astype(float), (5, 5), 1.)
        gradients.append([cv.Sobel(gray, -1, i, 1-i, ksize=3) for i in (1, 0)])
    poses = []
    # The first two cylinders rest on the pile, the third is upright.
    # The remaining five lie on the table. The fit keeps these support classes.
    for i, (p, q) in enumerate(axes):
        d = q-p
        pose = np.r_[(p+q)/2, np.degrees(np.arctan2(d[1], d[0])), 0.]
        if i == 2:
            pose[2:] = [12.5, 0., 90.]
        if i < 2:
            pose[2] = 27.
        poses.append(pose)
    start = np.array(poses)
    scale = np.array([1.5, 1.5, .45, 4., 1.5])
    centres = [-cam[2].T @ cam[3] for cam in cameras]
    for radius in (9., 6., 4., 3., 2.):
        shells = [[outline(pose, cam) for pose in poses] for cam in cameras]
        for i, pose in enumerate(poses):
            matches = []
            for k, cam in enumerate(cameras):
                uv, norm = samples(shells[k][i])
                keep = np.ones(len(uv), bool)
                depth = np.linalg.norm(pose[:3] - centres[k])
                for j, other in enumerate(poses):
                    if j == i or np.linalg.norm(other[:3]-centres[k]) >= depth:
                        continue
                    hull = cv.convexHull(shells[k][j].astype(np.float32))
                    keep &= np.array([cv.pointPolygonTest(hull, tuple(u), True) < -2. for u in uv])
                uv, norm = uv[keep], norm[keep]
                if not len(uv):
                    continue
                shifts = np.arange(-radius, radius+.01, .5)
                rays = uv[:, None] + norm[:, None]*shifts[:, None]
                g = np.stack([map_coordinates(img, rays[..., ::-1].transpose(2, 0, 1),
                                               order=1) for img in gradients[k]], axis=-1)
                strength = np.abs(np.sum(g * norm[:, None], axis=2))
                quality = strength**2 / (24. + np.linalg.norm(g, axis=2))
                quality *= np.exp(-.5*(shifts/radius)**2)
                ix = quality.argmax(axis=1)
                ok = (quality.max(axis=1) > 18.) & (ix > 0) & (ix < len(shifts)-1)
                edges = uv[ok] + shifts[ix[ok], None]*norm[ok]
                n = norm[ok]
                matches.append((cam, n, (edges*n).sum(axis=1)))
            fields = [0, 1] if i == 2 else ([0, 1, 2, 3, 4] if i < 2 else [0, 1, 3])

            def residual(v):
                x = pose.copy()
                x[fields] = v
                parts = [2.*(x-start[i])/scale]
                for cam, n, offset in matches:
                    contour = outline(x, cam)
                    parts.append((contour @ n.T).max(axis=0)-offset)
                return np.concatenate(parts)

            pose[fields] = least_squares(residual, pose[fields], loss="soft_l1",
                                         max_nfev=12).x
    result = []
    for pose in poses:
        c, u, _ = profile(pose)
        result.append((c - 12.5*u, c + 12.5*u))
    return result


def scan_surface(axes, bevel=0.9):
    """Cast parallel vertical rays at cell centres, then filter the top surface."""
    grid = (np.arange(240) - 119.5) * 0.5
    x, y = np.meshgrid(grid, grid)
    z = np.zeros_like(x)
    for p, q in axes:
        c = (p + q) / 2
        u = (q - p) / np.linalg.norm(q - p)
        window = np.hypot(x-c[0], y-c[1]) <= 16
        xy = np.column_stack((x[window]-c[0], y[window]-c[1]))
        hxy = xy @ u[:2]
        rxy = (xy*xy).sum(axis=1)
        # The signed distance to a cylinder with a rounded lip is the
        # distance to the inset sharp cylinder minus the fillet radius.
        dz = np.full(len(xy), 16.)
        for _ in range(75):
            h = hxy + dz*u[2]
            axial = np.abs(h) - (12.5 - bevel)
            radial = np.sqrt(np.maximum(0., rxy + dz*dz - h*h)) - (9. - bevel)
            step = np.hypot(np.maximum(0., axial), np.maximum(0., radial)) - bevel
            dz = np.maximum(-16., dz - step)
        z[window] = np.maximum(z[window], np.where(step <= 1e-4, dz + c[2], 0.))
    filtered = median_filter(z, size=3)
    keep = filtered > 1.
    return np.column_stack((x[keep], y[keep], filtered[keep]))


def fitted_surface():
    assets = ROOT / "environment/assets"
    rig = json.loads((assets / "rig.json").read_text())
    marks = json.loads((ROOT / "solution/rims.json").read_text())
    images = [cv.imread(str(assets / f)) for f in rig["cameras"]]
    cameras = [fit_camera(im, cfg) for im, cfg in zip(images, rig["cameras"].values())]
    axes = refine(images, cameras, rim_axes(cameras, marks))
    return scan_surface(axes), rig["mounts"]


def estimate():
    surface, mounts = fitted_surface()
    results = {k: strike(surface, *q) for k, q in mounts.items()}
    angle, offset = mounts["G01"]
    c, s = np.cos(np.radians(angle)), np.sin(np.radians(angle))
    x, y, z = surface.T
    valid = np.abs(-s*x + c*y - offset) <= 4.
    index = np.argmax(np.where(valid, np.arctan2(z, 51.-c*x-s*y), -1.))
    print("G01 fitted contact (mm)", surface[index])
    return results


if __name__ == "__main__":
    cv.setNumThreads(1)
    Path(sys.argv[1]).write_text(json.dumps(estimate(), indent=2) + "\n", encoding="utf-8")
