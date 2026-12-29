"""Prediction from the prompt and non-image data alone. Run from the task root."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
A = ROOT / "environment" / "assets"


def load(filename):
    return json.loads((A / filename).read_text(encoding="utf-8"))


def run():
    from itertools import permutations
    import numpy as np
    from scipy.spatial.distance import cdist
    log = load("log.json")
    output = {}
    for view, guides in log["views"].items():
        options = {}
        for key, row in log["batches"].items():
            if row["photo"] != view:
                continue
            options[key] = []
            for perm in permutations(range(3)):
                yes = [[x, row["y"][perm[i]]] for i, x in enumerate(row["x"])]
                no = [[x, y] for i, x in enumerate(row["x"])
                      for j, y in enumerate(row["y"]) if j != perm[i]]
                if cdist(no, guides["examples"]).min() >= .60*guides["pitch"]:
                    options[key].append((list(perm), np.asarray(yes), np.asarray(no)))

        def compatible(a, b):
            return (min(cdist(a[2], b[1]).min(), cdist(b[2], a[1]).min()) >= .60*guides["pitch"]
                    and cdist(a[1], b[1]).min() > 0)

        admissible = {}
        for k, first in options.items():
            for m, second in options.items():
                if k == m:
                    continue
                for i, a in enumerate(first):
                    admissible[k, i, m] = {j for j, b in enumerate(second) if compatible(a, b)}

        def solve(choices, picked):
            if not choices:
                return picked
            k = min(choices, key=lambda z: len(choices[z]))
            for i in sorted(choices[k]):
                remaining = {m: js & admissible[k, i, m] for m, js in choices.items() if m != k}
                if all(remaining.values()):
                    answer = solve(remaining, dict(picked, **{k: i}))
                    if answer:
                        return answer
            return None

        start = {k: set(range(len(v))) for k, v in options.items()}
        selected = solve(start, {})
        assert selected
        for key, i in selected.items():
            output[key] = [j + 1 for j in options[key][i][0]]
    return output


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
