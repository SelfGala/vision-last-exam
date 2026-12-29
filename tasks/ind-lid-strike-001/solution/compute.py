"""Reconstruct the capacitor bodies from visible rims and solve lid contact."""
import json
import os
from pathlib import Path

import cv2 as cv
import numpy as np
from scipy.optimize import least_squares


def fit_camera(image, spec):
    detector = cv.aruco.ArucoDetector(cv.aruco.getPredefinedDictionary(cv.aruco.DICT_5X5_1000))
    corners, ids, _ = detector.detectMarkers(image)
    xy, world = [], []
    for tag, vertices in spec["tags"].items():
        idx = ids.ravel().tolist().index(int(tag))
        xy.extend(corners[idx][0])
        world.extend(vertices)
    xy = np.asarray(xy, np.float32)
    cv.cornerSubPix(cv.cvtColor(image, cv.COLOR_BGR2GRAY), xy, (5, 5), (-1, -1), (3, 35, 0.002))
    K, D = np.array(spec["K"]), np.array(spec["distortion"])
    ok, r, t = cv.solvePnP(np.float64(world), xy.astype(float), K, D)
    assert ok
    # solvePnP received a planar target. Our positive height is toward the cameras.
    return K, D, cv.Rodrigues(r)[0] @ np.diag([1., 1., -1.]), t.ravel()


def project(camera, points):
    K, D, R, t = camera
    p = np.ascontiguousarray(points @ R.T + t)
    zero = np.zeros(3)
    return cv.projectPoints(p, zero, zero, K, D)[0][:, 0]


def on_plane(camera, uv, z):
    K, D, R, t = camera
    center = -R.T @ t
    xy = cv.undistortPoints(np.float64([[uv]]), K, D).ravel()
    d = R.T @ np.r_[xy, 1.]
    return center + (z - center[2]) * d / d[2]


def rim_center(cameras, pair):
    def residual(x):
        return np.concatenate([project(c, x[None])[0] - uv for c, uv in zip(cameras, pair)])
    return least_squares(residual, [0., 0., 20.]).x


def can(p, q, bevel=0.9):
    # Fit the nominal package length about the two measured end centers.
    mid = (p + q) / 2
    axis = (q - p) / np.linalg.norm(q - p)
    x = np.cross(np.eye(3)[np.argmin(abs(axis))], axis)
    x /= np.linalg.norm(x)
    y = np.cross(axis, x)
    theta = np.arange(256)[:, None] * (2 * np.pi / 256)
    circle = x * np.cos(theta) + y * np.sin(theta)
    samples = []
    for sign in [-1, 1]:
        for angle in np.linspace(0, np.pi / 2, 7):
            a = 12.5 - bevel * (1 - np.cos(angle))
            r = 9.0 - bevel * (1 - np.sin(angle))
            samples.append(mid + sign * a * axis + r * circle)
    return np.vstack(samples)


def scene(cameras, measurements, bevel=0.9):
    a, b, c, d, top = [rim_center(cameras, x) for x in measurements["raised"]]
    axes = [(a, b), (c, d), (top * [1., 1., 0.], top)]
    for ends in measurements["floor"]:
        axes.append(tuple(on_plane(cameras[k], uv, 9.) for k, uv in ends))
    return [dense(p, q, bevel) for p, q in axes]


def dense(p,q,bevel=.9):
    mid=(p+q)/2
    axis=(q-p)/np.linalg.norm(q-p)
    x=np.cross(np.eye(3)[np.argmin(abs(axis))],axis)
    x/=np.linalg.norm(x)
    y=np.cross(axis,x)
    theta=np.arange(240)[:,None]*(2*np.pi/240)
    circle=x*np.cos(theta)+y*np.sin(theta)
    # The blade can land on the cylindrical flank or inside a cap.
    samples=[can(p,q,bevel)]
    for w in np.arange(-12.5+bevel,12.5-bevel,.23):
        samples.append(mid+w*axis+9*circle)
    for sign in (-1,1):
        for radius in np.arange(0,9.-bevel,.25):
            samples.append(mid+sign*12.5*axis+radius*circle)
    return np.vstack(samples)


def strike(points,azimuth,offset,halfwidth=4.):
    a=np.deg2rad(azimuth)
    c,s=np.cos(a),np.sin(a)
    x,y,z=points.T
    inside=np.abs(-s*x+c*y-offset)<=halfwidth
    d=51-c*x[inside]-s*y[inside]
    angles=np.degrees(np.arctan2(z[inside],d))
    j=angles.argmax()
    return [round(float(angles[j]),6),round(float(d[j]),6)]


def main():
    root = Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace"))
    spec = json.loads((root / "rig.json").read_text())
    cameras = [fit_camera(cv.imread(str(root / name)), cfg)
               for name, cfg in spec["cameras"].items()]
    annotated = json.loads(Path(__file__).with_name("rims.json").read_text())
    points = np.vstack(scene(cameras, annotated))
    result = {k: strike(points, *q) for k, q in spec["mounts"].items()}
    (root / "answer.json").write_text(json.dumps(result) + "\n")


if __name__ == "__main__":
    main()
