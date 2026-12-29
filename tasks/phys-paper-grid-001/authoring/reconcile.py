"""Audit the fixed DOT P01 crops, measured positions and withheld UV photographs."""
from pathlib import Path
import hashlib
import json
import sys

import cv2 as cv
import numpy as np
from scipy.spatial.transform import Rotation

HERE = Path(__file__).resolve().parent
ASSETS = HERE.parent / "environment" / "assets"
SRC = json.loads((HERE / "source.json").read_text(encoding="utf-8"))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def camera(path, index):
    line = next(line for line in path.read_text().splitlines() if line.startswith(f"cam{index:03d}:"))
    v = np.fromstring(line.split(":")[1], sep=" ")
    f, u, v0, ar, s = v[:5]
    K = np.array([[f, s, u], [0, f*ar, v0], [0, 0, 1.]])
    R = Rotation.from_quat(v[[11, 12, 13, 10]]).as_matrix()
    return K, R, v[14:17], v[5:10]


def uv_offsets(xyz, uv, info):
    """Displacement in pixels between projected XYZ and the two fluorescent ridge centres."""
    K, R, t, dist = info
    pixels = cv.projectPoints((xyz @ R.T + t).reshape(-1, 3), np.zeros(3),
                              np.zeros(3), K, dist)[0].reshape(13, 15, 2)
    signal = uv[:, :, 0].astype("f") - uv[:, :, 2].astype("f")
    yy, xx = np.mgrid[-15:16, -15:16]

    def ridge(patch):
        profile = np.median(patch[np.abs(yy[:, 0]) >= 8], axis=0)
        weights = np.maximum(profile - profile.min() - np.ptp(profile)*.45, 0)
        assert weights.sum() > 0
        return weights @ xx[0] / weights.sum()

    for r in (3, 6, 9):
        for c in (3, 7, 11):
            dx = (pixels[r, c+1] - pixels[r, c-1]) / 96
            dy = (pixels[r+1, c] - pixels[r-1, c]) / 96
            area = pixels[r, c] + xx[..., None]*dx + yy[..., None]*dy
            local = cv.remap(signal, area[:, :, 0].astype("f"),
                             area[:, :, 1].astype("f"), cv.INTER_LINEAR)
            yield float(np.linalg.norm(dx*ridge(local) + dy*ridge(local.T)))


def check(raw):
    cfg = json.loads((ASSETS / "calibration.json").read_text())
    calib = raw / "cam_info" / "calib_info.txt"
    assert digest(calib) == SRC["cam_info_sha256"]
    for key, item in SRC["views"].items():
        l, t, w, h = item["crop_xywh"]
        K, R, T, D = camera(calib, item["camera"])
        assert not np.any(D)
        K[:2, 2] -= np.array([l, t])
        assert np.allclose(K @ np.c_[R, T], cfg["projection_matrices"][key], atol=1e-7, rtol=1e-10)
    frames = [1] + list(range(91, 1712, 90)) + [1799]
    truth, residuals = {}, []
    visibility, all_corners, near_edge = [], [], {}
    for n, frame in enumerate(frames):
        key = f"Q{n:02d}" if n else "reference"
        info = SRC["inputs"][key]
        assert info["frame"] == frame
        stub = f"frame{frame:06d}_cam"
        xyz_file = raw / "coordinates" / "3d" / (stub + "001.txt")
        uv = raw / "images" / "uv_view" / (stub + "006.jpg")
        assert digest(xyz_file) == info["XYZ"] and digest(uv) == info["UV"]
        xyz = np.loadtxt(xyz_file, delimiter=",").reshape(13, 15, 3)
        visible = []
        for name, item in SRC["views"].items():
            photo = raw / "images" / "normal_view" / (stub + f'{item["camera"]:03d}.jpg')
            assert digest(photo) == info[name]
            x, y, w, h = item["crop_xywh"]
            view = cv.cvtColor(cv.imread(str(photo)), cv.COLOR_BGR2GRAY)[y:y+h, x:x+w]
            posted = cv.imread(str(ASSETS / f"{key}_{name}.png"), 0)
            assert np.mean(cv.absdiff(posted, view)) < .5
            P = np.asarray(cfg["projection_matrices"][name])
            image = xyz @ P[:, :3].T + P[:, 3]
            u, v = np.moveaxis(image[:, :, :2] / image[:, :, 2:], -1, 0)
            inside = (-.5 <= u) & (u < w-.5) & (-.5 <= v) & (v < h-.5)
            gap = np.minimum.reduce([u+.5, w-.5-u, v+.5, h-.5-v])
            for i in (3, 6, 9):
                for j in (3, 7, 11):
                    if n and abs(gap[i, j]) < 1:
                        near_edge[f"{key}_r{i}_c{j}_{name}"] = round(float(gap[i, j]), 4)
            all_corners.append(int(inside[::12, ::14].sum()))
            visible.append(inside[3:10:3, 3:12:4].astype(int))
        if not n:
            assert xyz.round(6).tolist() == cfg["reference_xyz"]
            continue
        visibility.extend(np.sum(visible, axis=0).ravel().tolist())
        residuals.extend(uv_offsets(xyz, cv.imread(str(uv)), camera(calib, 6)))
        for i in (3, 6, 9):
            for j in (3, 7, 11):
                truth[f"{key}_r{i}_c{j}"] = xyz[i, j].round(6).tolist()

    assert truth == json.loads((HERE.parent / "tests" / "gt.json").read_text())
    print(json.dumps({"images": 42, "positions": len(truth),
                      "within_one_pixel_of_crop_signed_clearance_px": near_edge,
                      "visible_corners_per_image": sorted(set(all_corners)),
                      "target_projections_0_1_2_views": [visibility.count(i) for i in range(3)],
                      "UV_ridge_distance_pixels_median_p95_max":
                          np.percentile(residuals, [50, 95, 100]).round(4).tolist()}, indent=2))


if __name__ == "__main__":
    check(Path(sys.argv[1]))
