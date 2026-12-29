"""A non-visual control based on angular activity alone."""
import itertools
import json
from pathlib import Path
import numpy as np


def predict(root):
    cfg = json.loads((root / "camera.json").read_text())
    out = []
    for key, count in cfg["frame_counts"].items():
        data = np.loadtxt(root / (key + ".csv"), delimiter=",", skiprows=1)
        rate = np.stack([np.interp(np.arange(count) * 1000/cfg["fps"] + 16, data[:, 0], axis)
                         for axis in data[:, 1:].T], axis=1)
        strength = np.linalg.norm(np.diff(rate, axis=0), axis=1)
        # Guess the most active five-frame cut of each complete one-second block.
        for first in range(30, count-59, 30):
            score = np.convolve(strength[first:first+29], np.ones(4), mode="valid")
            out.append((float(score.max()), key, first + int(score.argmax())))
    order = [[name, start] for _, name, start in sorted(out, reverse=True)[:111]]
    gaps = [s[:i]+"-"+s[i:] for s in map("".join, itertools.permutations("ABCD"))
            for i in (1, 2, 3)]
    return {f"P{i+1:03d}": pair + [gaps[i % len(gaps)]] for i, pair in enumerate(order)}


if __name__ == "__main__":
    print(json.dumps(predict(Path(__file__).resolve().parents[1] / "environment" / "assets")))
