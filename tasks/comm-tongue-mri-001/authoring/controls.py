"""Test what carries speech correspondence in exactly the released windows."""
from pathlib import Path
import itertools
import json
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "solution"))
from scipy.optimize import linear_sum_assignment
from solver import affinity, features, signals, similarities


def voice_features(clips):
    # Each speech frame has the same 46-ms support as in solver.py.
    centers = np.rint((np.arange(16) + 0.5) * len(clips[0][1]) / 16).astype(int)
    idx = np.clip(centers[:, None] + np.arange(-368, 368), 0, len(clips[0][1]) - 1)
    pitch, energy = [], []
    for _, samples in clips:
        win = samples[idx].copy()
        win -= win.mean(axis=1, keepdims=True)
        energy.append(np.log(1e-10 + np.mean(win**2, axis=1)))
        win *= np.hanning(win.shape[-1])
        ac = np.fft.irfft(abs(np.fft.rfft(win, 2048))**2, 2048)[:, :201]
        ac /= ac[:, :1] + 1e-12
        # A single dominant period per frame, in the range 80 to 400 Hz.
        pitch.append(np.log(16000 / (40 + np.argmax(ac[:, 40:], axis=1))))
    return np.array(energy)[:, :, None], np.array(pitch)[:, :, None]


def main():
    data = signals(ROOT / "environment/assets")
    n = len(data)
    orders = np.array(list(itertools.permutations(range(n))), dtype=np.int16)
    image, spectrum = map(np.array, zip(*(features(v, a, 32, 0.75) for v, a in data)))
    spectrum -= 0.6 * spectrum.mean(axis=2, keepdims=True)
    spectrum /= np.maximum(0.25, spectrum.std((0, 1)))
    energy, pitch = voice_features(data)
    visual = similarities(image, 0.05, 0.8, 1)

    def weigh(signal):
        sound = similarities(signal, 0.05, 0.8, 1)
        return np.einsum("ijk,abk->ijab", visual, sound, optimize=True)

    def evaluate(weights):
        score = np.zeros(len(orders))
        for i in range(n):
            for j in range(i):
                score += weights[i, j, orders[:, i], orders[:, j]]
        return score

    orig = weigh(spectrum)
    assert np.allclose(orig, affinity(data))
    trials = {"full spectrum": evaluate(orig),
              "log energy": evaluate(weigh(energy)),
              "dominant period": evaluate(weigh(pitch)),
              "reverse audio frames": evaluate(weigh(spectrum[:, ::-1]))}
    # The key and model answer enter only for grading.
    def permutation(file):
        m = json.loads((ROOT / file).read_text(encoding="utf8"))
        return np.array([int(m[k][1:]) - 1 for k in sorted(m)])
    # A direct within-pair energy baseline collapses the image to one number per frame.
    darkness = np.array([-(v.mean((1, 2))) for v, _ in data])
    corr = np.corrcoef(np.vstack([darkness, energy[:, :, 0]]))[:n, n:]
    simple = linear_sum_assignment(-corr)[1]
    # Without any video information, try ordering the sounds by energy.
    rms_order = np.argsort([np.mean(sound ** 2) for _, sound in data])
    sizes = {f.stat().st_size for f in (ROOT / "environment/assets").glob("*.wav")}
    assert len(sizes) == 1
    truth = permutation("tests/gt.json")
    for order in (rms_order, rms_order[::-1]):
        print("audio power in video ID order", int(sum(order == truth)), "pairs")
    print("frame darkness vs. log energy", int(np.sum(simple == truth)), "pairs")
    blind = permutation("authoring/blind.json")
    for label, scores in trials.items():
        order = np.argsort(-scores)
        match = np.sum(orders[order[0]] == truth)
        source_pos = int(np.argmax(np.all(orders[order] == truth, axis=1))) + 1
        print(label, int(match), "pairs, source rank", source_pos, "of", len(scores))
        if label == "full spectrum":
            wrong = np.flatnonzero(np.all(orders == blind, axis=1)).item()
            print("winner, runner-up, blind", scores[order[0]], scores[order[1]], scores[wrong])
            print("runner-up changes", (np.flatnonzero(orders[order[1]] != truth)+1).tolist())
            print("blind rank", int(np.sum(scores > scores[wrong]))+1)
            assert source_pos == 1 and scores[order[0]] > scores[order[1]]


if __name__ == "__main__":
    main()
