"""Recover synchronous sleeve movement from the release clips alone."""

import itertools
import json
from pathlib import Path
import sys

import cv2 as cv
import numpy as np


def read(file):
    cap = cv.VideoCapture(str(file))
    frames = []
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        frames.append(cv.cvtColor(frame, cv.COLOR_BGR2GRAY))
    cap.release()
    gray = np.stack(frames)
    if gray.shape != (9, 154, 178):
        raise ValueError(f"Unexpected clip shape for {file.name}")
    # In either view the distal direction will now be towards the right.
    if file.stem.startswith("Take"):
        gray = gray[:, :, ::-1]
    return np.ascontiguousarray(gray[:, :, 40:])


def vertical(clip, width, top):
    y, x = np.indices(clip.shape[1:])
    samples = []
    for a, b in zip(clip, clip[1:]):
        field = cv.calcOpticalFlowFarneback(a, b, None, 0.5, 3, width, 4, 7, 1.5, 0)
        dark = cv.GaussianBlur((a < 56).astype("float32"), (21, 21), 4)
        sleeve = (a < 80) & (dark > 0.5) & (x > 35) & (y < top)
        if not np.any(sleeve):
            raise ValueError("Empty support")
        samples.append(np.mean(field[:, :, 1][sleeve]))
    return np.array(samples, dtype=np.float64)


def solve(directory, width=27, top=100):
    cv.setNumThreads(1)
    give, take = [sorted(directory.glob(prefix + "*.avi")) for prefix in ("Give", "Take")]
    if len(give) != 6 or len(take) != 6:
        raise ValueError("Expected six pairs")

    def features(paths):
        motion = np.stack([vertical(read(f), width, top) for f in paths])
        centered = motion - motion.mean(axis=1, keepdims=True)
        return centered / np.linalg.norm(centered, axis=1, keepdims=True)

    scores = features(give) @ features(take).T
    assignments = itertools.permutations(range(6))
    ranked = sorted(((scores[np.arange(6), p].sum(), p) for p in assignments), reverse=True)
    print("Best and next score", ranked[0][0], ranked[1][0], file=sys.stderr)
    if ranked[0][0] - ranked[1][0] <= 1e-5:
        raise ValueError("Ambiguous scores")
    return {g.stem: take[j].stem for g, j in zip(give, ranked[0][1])}


if __name__ == "__main__":
    print(json.dumps(solve(Path(sys.argv[1]))))
