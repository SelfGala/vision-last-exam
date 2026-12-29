"""Calibrate a spatially varying polarization model from pooled readings."""
import json
import os
from pathlib import Path

import cv2
import numpy as np


def observations(folder):
    files = [folder/f"{shot}_{a:03d}.png"
             for shot in ("I", "II") for a in (0, 45, 90, 135)]
    images = np.stack([cv2.imread(str(f), 0) for f in files], -1)
    meter = json.loads((folder/"meter.json").read_text(encoding="utf-8"))
    locations = np.array([item["centers"] for item in meter["pools"]])
    readings = np.array([item["mean"] for item in meter["pools"]]) / 255
    xy = np.array(list(meter["spots"].values())).reshape(-1, 2)
    all_xy = np.vstack([locations.reshape(-1, 2), xy])
    x, y = all_xy.T
    signal = cv2.blur(images.astype(float), (11, 11))[y, x] / 255
    return list(meter["spots"]), all_xy, signal, readings


def angular(z):
    # Intensity and two signed linear polarization components.
    return np.column_stack([z.mean(1), (z[:, 0]-z[:, 2])/2, (z[:, 1]-z[:, 3])/2])


def channel_features(signal):
    a, b = signal[:, :4], signal[:, 4:]
    # A reflection may move to a different part of the pane in the second shot.
    return np.column_stack([angular(a), angular(b), np.minimum(a, b)])


def field(xy, nx, ny):
    # A smooth response field with a penalty on short spatial wavelengths.
    ix, iy = np.arange(nx), np.arange(ny)
    fx = np.cos(np.pi * (xy[:, 0:1] + .5) * ix / 1224)
    fy = np.cos(np.pi * (xy[:, 1:2] + .5) * iy / 432)
    freq2 = ix[:, None]**2 + (iy * 1224 / 432)**2
    return ((fx[:, :, None] * fy[:, None, :]) / (1 + freq2 / 2.5**2)).reshape(len(xy), -1)


def estimate(xy, features, readings, nx=7, ny=4, ridge=3.e-5):
    n = 6 * len(readings)
    basis = field(xy, nx, ny)
    design = (basis[:, :, None] * features[:, None, :]).reshape(len(xy), -1)
    # Each instrument value constrains one average of six different responses.
    # No individual reference readings need to be estimated at calibration sites.
    design -= design[:n].mean(0)
    pooled = design[:n].reshape(len(readings), 6, -1).mean(1)
    target = readings - readings.mean()
    gram = pooled @ pooled.T
    alpha = np.linalg.solve(gram + ridge * np.eye(len(gram)), target)
    beta = pooled.T @ alpha
    return (readings.mean() + design[n:] @ beta) * 255


def contrast(values):
    return values[::2] - values[1::2]


def answer(delta):
    # Halfway between the two permitted contrast regimes.
    return "T" if abs(delta) < 21 else "A" if delta > 0 else "B"


def solve(root):
    result = {}
    for folder in sorted(root.glob("pane_*")):
        keys, xy, signal, readings = observations(folder)
        pred = estimate(xy, channel_features(signal), readings)
        result.update({k: answer(d) for k, d in zip(keys, contrast(pred))})
    return result


if __name__ == "__main__":
    root = Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace"))
    (root/"answer.json").write_text(json.dumps(solve(root))+"\n", encoding="utf-8")
