"""Estimate the audio/video assignment from the released recordings alone."""

from itertools import chain, permutations
import json
from pathlib import Path
import sys
import wave

import cv2 as cv
import numpy as np
from scipy.ndimage import gaussian_filter


def signals(folder):
    # Pairing by ordinal here only establishes row and column order.
    clips = []
    for i in range(1, 10):
        capture = cv.VideoCapture(str(folder / f"V{i:02}.avi"))
        frames = []
        while True:
            ok, frame = capture.read()
            if not ok:
                break
            frames.append(frame[:, :, 0])
        capture.release()
        with wave.open(str(folder / f"S{i:02}.wav"), "rb") as sound:
            samples = np.frombuffer(sound.readframes(sound.getnframes()), "<i2") / 32768.0
        assert len(frames) == 16 and len(samples) == 11044
        clips.append((np.array(frames), samples))
    return clips


def features(video, audio, bands, blur):
    n = len(video)
    image = gaussian_filter(video.astype(float), (0, blur, blur)).reshape(n, -1) / 255
    # Compare log band powers on a common clock, one 46 ms window per frame.
    hz = np.arange(513) * 16000 / 1024
    grid = np.geomspace(220, 7700, bands + 2)
    distance = np.abs(np.log(np.maximum(1, hz[:, None]) / grid[None, 1:-1]))
    bank = np.maximum(0, 1 - distance / np.log(grid[1] / grid[0]))
    bank /= bank.sum(axis=0)
    half = 368
    centres = np.rint((np.arange(n) + 0.5) * len(audio) / n).astype(int)
    samples = centres[:, None] + np.arange(-half, half)
    block = audio[np.clip(samples, 0, len(audio) - 1)]
    power = np.abs(np.fft.rfft(block * np.hanning(2 * half), 1024)) ** 2
    return image, np.log(1e-5 + power @ bank)


def similarities(z, ridge, white, lag):
    # A block for two clips contains all 16 x 16 frame-to-frame similarities.
    n, count, _ = z.shape
    if lag:
        ix = np.arange(count)[:, None] + np.arange(-lag, lag + 1)
        z = z[:, np.clip(ix, 0, count - 1)].reshape(n, count, -1)
    z = z - z.mean(axis=(0, 1))
    z = z.reshape(n * count, -1)
    gram = z @ z.T
    gram /= np.mean(np.diag(gram))
    eigen, vectors = np.linalg.eigh(gram / (n * count))
    eigen = np.maximum(eigen, 0)
    # Partial whitening keeps a global energy change from dominating the score.
    weights = eigen ** (1 - 0.35 * white) / (eigen + ridge) ** (0.65 * white)
    smooth = vectors @ np.diag(weights) @ vectors.T
    norms = np.sqrt(np.diag(smooth) + 1e-12)
    smooth /= np.sqrt(np.outer(norms, norms))
    blocks = smooth.reshape(n, count, n, count).transpose(0, 2, 1, 3)
    blocks = blocks.reshape(n, n, -1)
    return blocks / np.linalg.norm(blocks, axis=2, keepdims=True)


def affinity(clips, wh=0.6, k=0.05, white=0.8, lag=1, nw=32, sd=0.75):
    data = [features(*clip, nw, sd) for clip in clips]
    x, y = (np.array(channel) for channel in zip(*data))
    y -= wh * y.mean(axis=2, keepdims=True)
    y /= np.maximum(0.25, y.std((0, 1)))
    a = similarities(x, k, white, lag)
    b = similarities(y, k, white, lag)
    return np.einsum("ijk,abk->ijab", a, b, optimize=True)


def search(weights):
    n = len(weights)
    orders = np.fromiter(chain.from_iterable(permutations(range(n))), np.int16).reshape(-1, n)
    scores = np.zeros(len(orders))
    for i in range(n):
        for j in range(i):
            scores += weights[i, j, orders[:, i], orders[:, j]]
    best = np.argsort(-scores)[:2]
    return scores[best], orders[best]


def solve(folder):
    scores, orders = search(affinity(signals(folder)))
    assert scores[0] > scores[1]
    return {f"V{i:02}": f"S{j + 1:02}" for i, j in enumerate(orders[0], 1)}


if __name__ == "__main__":
    print(json.dumps(solve(Path(sys.argv[1]))))
