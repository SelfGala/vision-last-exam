# Restoring an inspector's count

## What the counter recorded

[StackCounting](https://doi.org/10.5281/zenodo.15609540) supplies the photographs and manual clicks in `visible_count_2d.json`. Each batch preserves the three x values and three y values. Match each x entry to its original y entry.

The comparison sheets start at [T001](batches_001.jpg), [T041](batches_041.jpg), [T081](batches_081.jpg) and [T121](batches_121.jpg). Each tile has three rows in supplied x order and three columns in supplied y order. The dot at the centre of a crop marks the proposed click. Green shows the source pairing and red an alternative. On the cereal rings, follow the rim around the empty centre. On beans, look for a change from continuous skin to the seam between two objects.

## How a batch qualifies

Use the rounded visible centres in 16 food and craft scenes. Let d be the median nearest-neighbour distance in the photograph. A centre must be at least 0.95d from its nearest neighbour. For each triple check every false x/y crossing against the full annotation file. Its distance to the closest mark must be at least 0.60 times the larger of d and that mark's own neighbour spacing. Limit each hull half-plane violation to 0.60d. A seeded shuffle of qualifying triples followed by a disjoint greedy pass gives 132 batches in 15 photos. The remaining scene has no qualifying triple.

Five other centres per photo illustrate placement. The [oracle](../solution/compute.py) tests all nine intersections against the original click set. Exactly one in each row and column is present. Run `python authoring/replay.py PATH_TO/Stacks-2D-Real` from the task root with NumPy and OpenCV to verify [source hashes](source.json), crops, centring examples, disjoint membership and all 792 false crossings. The smallest separation is 0.60096 of the published pitch.

## Spacing and local appearance controls

[sidecar.py](sidecar.py) enforces the stated separation from examples and candidate taps across the whole photo. Its search finds a feasible set of permutations agreeing on 24/132 batches. Run `python authoring/controls.py` with SciPy, NumPy and OpenCV to score all six permutations by simple appearance rules. The [21 controls](diagnostic.json) include local intensity, chroma, texture and distance to intact examples. The best reaches 56/132.

## T083 on P01

In [T083](batches_081.jpg), compare the rings around each candidate centre with the [P01 photograph](../environment/assets/P01.png). High returned `[3, 2, 1]`. The original log and xhigh both give `[1, 2, 3]`.

| x in the log | Recorded y | High y | High distance to the nearest recorded centre |
|---:|---:|---:|---:|
| 380 | 42 | 394 | 14.14 px |
| 439 | 426 | 426 | 0 px |
| 257 | 394 | 42 | 14.14 px |

Each swapped tap lands 0.70 of P01’s 20.16 px pitch from the nearest original click. High and xhigh agreed on the other 131 batches.

### Four pairings survive the spacing check

Fix the other 23 P01 batches at their recorded assignments. For each candidate in T083, measure the minimum distance from an unselected crossing to a selected tap or an intact example across P01. The cutoff is 0.60 × 20.16 = 12.096 pixels. The recorded permutation and High’s swap both have a minimum of 12.73 pixels. Four permutations survive this partial-log check, and only one matches the original annotations.

From the task root, the following check prints `123`, `213`, `312` and `321`.

```python
import json
from itertools import permutations
from math import dist
from pathlib import Path

log = json.loads(Path("environment/assets/log.json").read_text())
gt = json.loads(Path("tests/gt.json").read_text())
view = log["views"]["P01"]
for perm in permutations([1, 2, 3]):
    yes, no = list(view["examples"]), []
    for key, row in log["batches"].items():
        if row["photo"] != "P01":
            continue
        chosen = perm if key == "T083" else gt[key]
        for x, j in zip(row["x"], chosen):
            for i, y in enumerate(row["y"], 1):
                (yes if i == j else no).append([x, y])
    separation = min(dist(a, b) for a in yes for b in no)
    if len({tuple(p) for p in yes}) == len(yes) and separation >= .60 * view["pitch"]:
        print("".join(map(str, perm)), round(separation, 2))
```

## Blind evaluation

GPT-6.3 Astra High and xhigh each ran once in a fresh context with local Python and image inspection, offline by instruction (`web_search = 0`).

| Attempt | Complete batches | Correct taps | Reward |
|---|---:|---:|---:|
| [High](high.json) | 131/132 | 394/396 | 0 |
| [xhigh](visual.json) | 132/132 | 396/396 | 1 |

High checked permutations and neighbour spacing. The xhigh run compared enlarged patches and overlays with local visual classifiers and identified T083, T121 and T130 as its three least certain batches. The [prompt-only](text.json) and [metadata-only](sidecar.json) controls got 14/132 and 24/132, both with reward 0.

Run `python authoring/regrade.py` from the task root to check [input hashes](manifest.json), replay the [saved answers](runs.json) through the verifier and verify T083 against the recorded clicks.
