"""Evaluate temporal alignment and the closest competing handovers."""
import itertools
import json
from pathlib import Path
import sys

import cv2 as cv
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "solution"))
from solver import read, vertical


def traces(prefix):
    paths = sorted((ROOT / "environment/assets").glob(prefix + "*.avi"))
    return np.stack([vertical(read(p), 27, 100) for p in paths])


def main():
    cv.setNumThreads(1)
    giver, receiver = traces("Give"), traces("Take")
    candidates = np.array(list(itertools.permutations(range(6))))

    def rank(g, r):
        pair = np.corrcoef(np.vstack((g, r)))[:6, 6:]
        totals = pair[np.arange(6), candidates].sum(axis=1)
        return pair, totals, np.argsort(-totals)

    # Reverse relative time and shift by one step in either direction, with no wrap.
    tests = {"synchronous": rank(giver, receiver), "reverse order": rank(giver, receiver[:, ::-1]),
             "receiver behind": rank(giver[:, 1:], receiver[:, :-1]),
             "receiver ahead": rank(giver[:, :-1], receiver[:, 1:])}
    omit = [rank(np.delete(giver, i, 1), np.delete(receiver, i, 1)) for i in range(8)]

    def order(path):
        mapping = json.loads((ROOT / path).read_text())
        return np.array([int(mapping[k][-2:]) - 1 for k in sorted(mapping)])

    for prefix, values in (("Give", giver), ("Take", receiver)):
        for i, trace in enumerate(values):
            print(f"{prefix}{i+1:02d}", " ".join(f"{x:.4f}" for x in trace))
    key = order("tests/gt.json")
    blind = order("authoring/blind.json")
    for label, (pairs, score, ranked) in tests.items():
        best, alt = candidates[ranked[:2]]
        print(label, "correct", int(sum(best == key)), "best", round(score[ranked[0]], 6),
              "next", round(score[ranked[1]], 6))
        if label == "synchronous":
            trial = np.where(np.all(candidates == blind, axis=1))[0].item()
            print("runner-up changes", list(map(int, np.where(best != alt)[0]+1)))
            print("blind score", score[trial], "rank", int(np.where(ranked == trial)[0][0]+1))
            change = np.flatnonzero(best != blind)
            for i in change:
                print("Give%02d" % (i+1), "matched and alternative correlation",
                      round(pairs[i, best[i]], 6), round(pairs[i, blind[i]], 6))
            assert np.array_equal(best, key) and score[ranked[0]] > score[ranked[1]]
    print("correct if each transition is omitted in turn",
          [int(sum(candidates[ranked[0]] == key)) for _, _, ranked in omit])


if __name__ == "__main__":
    main()
