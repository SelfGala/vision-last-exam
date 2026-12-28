"""Control for optical setup and compare different profile measurements."""
from collections import defaultdict
from pathlib import Path
import sys
import json

import cv2 as cv
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "solution"))
from solver import geometry, shape


def main():
    groups = defaultdict(list)
    ratios, background, mean = {}, {}, {}
    shifted = {}
    for path in sorted((ROOT / "environment/assets").glob("P??.png")):
        image = cv.imread(str(path), 0)
        name = path.stem
        setup, base = geometry(image)
        groups[setup].append(name)
        ratios[name] = [shape(image, base, delta) for delta in (21, 24, 27, 30)]
        shifted[name] = [shape(image, base + offset, delta)
                         for offset in range(-4, 5) for delta in (21, 24, 27, 30)]
        background[name] = image[:16, :104].mean()
        mean[name] = image.mean()

    def split(values, batches):
        labels = {}
        for names in batches:
            ordered = sorted(names, key=values.get)
            for i, name in enumerate(ordered):
                labels[name] = "ground" if i < len(ordered) // 2 else "flight"
        return labels

    # The label file never determines setup, threshold or ordering.
    pooled = [list(ratios)]
    individual = {k: ratios[k][1] for k in ratios}
    trials = {"mean brightness": split(mean, pooled),
              "upper background": split(background, pooled),
              "pooled shape": split(individual, pooled),
              "shape by setup": split(individual, groups.values())}
    key = json.loads((ROOT / "tests/gt.json").read_text())
    for label, pred in trials.items():
        print(label, "correct", sum(key[k] == v for k, v in pred.items()))
    source = json.loads((ROOT / "authoring/source.json").read_text())["takes"]
    for name, ids in sorted(groups.items()):
        recipes = defaultdict(list)
        for k in sorted(ids, key=individual.get):
            recipes[source[k]["metadata"]["fluid_label"]].append(key[k])
            print(name, k, key[k], " ".join(f"{v:.5f}" for v in ratios[k]))
        assert all(sorted(pair) == ["flight", "ground"] for pair in recipes.values())
        def profiles(condition):
            return np.array([ratios[k] for k in ids if key[k] == condition])
        gaps = profiles("flight").min(axis=0) - profiles("ground").max(axis=0)
        print(name, "between-group separation", gaps.round(5))
        assert gaps.min() > 0
        low = np.max([shifted[k] for k in ids if key[k] == "ground"], axis=0)
        high = np.min([shifted[k] for k in ids if key[k] == "flight"], axis=0)
        print(name, "minimum over 36 threshold and crop settings", round(float(min(high - low)), 5))
        assert (high > low).all()


if __name__ == "__main__":
    main()
