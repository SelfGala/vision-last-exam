"""Reconstruct low-frequency changes and score local time-of-arrival estimators."""
import argparse
import json
from pathlib import Path

import cv2 as cv
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
A = ROOT / "environment/assets"


def photos():
    gray = lambda s: cv.cvtColor(cv.imread(str(A / s)), cv.COLOR_BGR2GRAY)
    first, last = gray("start.png"), gray("finish.png")
    channels = [cv.imread(str(A / f"k{k}.png"), -1)[:, :, ::-1] for k in range(1, 8)]
    C = np.concatenate(channels, axis=2).reshape(-1, 21).T / 256
    t = np.arange(136)
    phases = np.arange(3)[None, :, None] * 2 * np.pi / 3
    cycles = np.arange(1, 8)[:, None, None]
    W = (1 + np.cos(2 * np.pi * t * cycles / 136 - phases)) / 136
    W = W.reshape(-1, len(t))
    # Match the endpoints with a ramp, then restore low Fourier modes of the residual.
    ramp = np.linspace(first.astype(float), last.astype(float), 136).reshape(136, -1)
    movie = ramp + np.linalg.pinv(W) @ (C - W @ ramp)
    return first.astype(float), last.astype(float), C[:3].mean(0).reshape(first.shape), movie.reshape(136, *first.shape)


def inspect(out, clip, pins):
    out.mkdir(parents=True, exist_ok=True)
    for t, frame in enumerate(clip):
        im = np.uint8(np.clip(frame, 0, 255))
        assert cv.imwrite(str(out / f"t{t:03}.png"), im)
    overlay = cv.imread(str(A / "finish.png"))
    for label, (x, y) in pins.items():
        cv.circle(overlay, (x, y), 3, (0, 0, 255), -1)
        cv.putText(overlay, label, (x - 13, y - 8), 0, .38, (0, 0, 0), 1, cv.LINE_AA)
    cv.imwrite(str(out / "pins.png"), overlay)


def scores(first, last, mean, clip, pins):
    yy, xx = np.indices(first.shape)
    stats = {}
    for radius in (5, 12, 20, 32, 45):
        q = {"mean_fraction": [], "gradient": [], "half_change": [], "end_match": []}
        for x, y in pins.values():
            idx = np.hypot(yy-y, xx-x) <= radius
            a, b, m = first[idx], last[idx], mean[idx]
            delta = b - a
            norm = max(1, delta @ delta)
            q["mean_fraction"].append((b-m) @ delta / norm)
            strip = clip[:, idx]
            q["gradient"].append(np.abs(np.diff(strip, axis=0)).mean(1).argmax())
            q["half_change"].append(np.argmax((strip-a) @ delta >= norm * .5))
            d = np.mean((strip-b)**2, axis=1)
            q["end_match"].append(np.argmax(d < max(1., np.mean(delta**2)*.25)))
        for kind, times in q.items():
            order = np.argsort(times, kind="stable")
            stats[kind + "_" + str(radius)] = dict(zip(pins, (np.argsort(order)+1).tolist()))
    return stats


def main(dest):
    pins = json.loads((A / "pins.json").read_text())
    first, last, mean, frames = photos()
    if dest:
        inspect(dest, frames, pins)
    attempts = scores(first, last, mean, frames, pins)
    truth = json.loads((ROOT / "tests/gt.json").read_text())
    print(json.dumps({k: sum(truth[p] == v for p, v in attempt.items())
                      for k, attempt in attempts.items()}, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("dest", type=Path, nargs="?")
    main(parser.parse_args().dest)
