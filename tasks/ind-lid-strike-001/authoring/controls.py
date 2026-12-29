"""Reproduce the direct silhouette baseline and inspect the image annotations."""
import json
import sys
from pathlib import Path

import cv2 as cv
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "solution"))
from compute import fit_camera, project, scene, strike


def mask(im, spec, camera, side):
    gray = cv.cvtColor(im, cv.COLOR_BGR2GRAY)
    kr = np.ones((5, 5), np.uint8)
    gradient = cv.dilate(gray, kr) - cv.erode(gray, kr)
    chroma = im.max(2) - im.min(2)
    xy = np.array([[-48, -49, 0], [48, -49, 0], [48, 49, 0], [-48, 49, 0]], float)
    near = xy if side == 0 else xy[[2, 3, 0, 1]]
    box = project(camera, near) + [[0, -115], [0, -115], [0, 30], [0, 30]]
    roi = cv.fillConvexPoly(np.zeros_like(gray), np.int32(box), 1)
    for world in spec["tags"].values():
        p = project(camera, np.array(world))
        cv.fillConvexPoly(roi, np.int32(p.mean(0) + (p-p.mean(0))*1.42), 0)
    support = ((chroma > 17) & (gray < 190)) | (gradient > 31) | (gray < 24) | (gray > 180)
    kernel = cv.getStructuringElement(cv.MORPH_ELLIPSE, (15, 15))
    m = cv.morphologyEx(np.uint8(support & (roi > 0)), cv.MORPH_CLOSE, kernel)
    contours, _ = cv.findContours(m, cv.RETR_EXTERNAL, cv.CHAIN_APPROX_SIMPLE)
    out = np.zeros_like(m)
    for contour in contours:
        if cv.contourArea(contour) > 1800:
            cv.drawContours(out, [contour], 0, 1, -1)
    return cv.erode(out, cv.getStructuringElement(cv.MORPH_ELLIPSE, (5, 5)))


def hull(cameras, silhouettes):
    y, x = np.mgrid[-49:49.1:0.5, -49:49.1:0.5]
    grid = np.column_stack([x.ravel(), y.ravel()])
    grid = grid[np.linalg.norm(grid, axis=1) <= 49]
    result = []
    for z in np.arange(1, 42.1, 0.5):
        v = np.column_stack([grid, np.full(len(grid), z)])
        for camera, m in zip(cameras, silhouettes):
            if not len(v):
                break
            u, w = np.rint(project(camera, v)).astype(int).T
            v = v[m[w, u] > 0]
        if len(v):
            result.append(v)
    return np.vstack(result)


def report(values, gold):
    e = np.abs(np.array([values[k] for k in gold]) - np.array(list(gold.values())))
    return {"max": e.max(0).round(5).tolist(), "rms": np.sqrt(np.mean(e**2, axis=0)).round(5).tolist(),
            "inside": int(((e[:, 0] <= 4) & (e[:, 1] <= 5)).sum()), "total": len(e)}


def run():
    a = ROOT / "environment/assets"
    rig = json.loads((a / "rig.json").read_text())
    gold = json.loads((ROOT / "tests/gt.json").read_text())
    marks = json.loads((ROOT / "solution/rims.json").read_text())
    cameras, silhouettes = [], []
    for side, (name, cfg) in enumerate(rig["cameras"].items()):
        img = cv.imread(str(a / name))
        camera = fit_camera(img, cfg)
        cameras.append(camera)
        silhouettes.append(mask(img, cfg, camera, side))
    bodies = scene(cameras, marks)

    def evaluate(v, width=4.):
        return report({k: strike(v, *args, halfwidth=width)
                       for k, args in rig["mounts"].items()}, gold)

    stats = {}
    for radius in (0, 1, 2):
        kernel = np.ones((1 + 2*radius, 1 + 2*radius), np.uint8)
        pair = [cv.erode(m, kernel) for m in silhouettes]
        stats[f"visual_hull_erosion_{radius}"] = evaluate(hull(cameras, pair))
    # Grant a 3-D model, then ignore lateral gating or bevel detail.
    stats["wide_plate"] = evaluate(np.vstack(bodies), 100.)
    for b in [0., 0.6, 0.9, 1.2]:
        stats[f"traced_rims_{b}"] = evaluate(np.vstack(scene(cameras, marks, b)))
    return stats


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
