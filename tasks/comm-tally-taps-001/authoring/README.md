# Restoring an inspector's count

## What the counter recorded

[StackCounting](https://doi.org/10.5281/zenodo.15609540) supplies the original photographs and manual clicks in `visible_count_2d.json`. The task asks for a discrete permutation of recorded coordinates. A solution never needs to predict the exact pixel a new observer would click.

The reviewer sheets start at [T001](batches_001.jpg), [T041](batches_041.jpg), [T081](batches_081.jpg) and [T121](batches_121.jpg). Each tile has three rows in supplied x order and three columns in supplied y order. The dot at the centre of a crop marks the proposed click. Green shows the source pairing and red an alternative. On the cereal rings, follow the rim around the empty centre. On beans, look for a change from continuous skin to the seam between two objects.

## How a batch qualifies

Use the rounded visible centres in 16 food and craft scenes. Let d be the median nearest-neighbour distance in the photograph. A centre must be at least 0.95d from its nearest neighbour. For each triple check every false x/y crossing against the full annotation file. Its distance to the closest mark must be at least 0.60 times the larger of d and that mark's own neighbour spacing. Limit each hull half-plane violation to 0.60d. A seeded shuffle of qualifying triples followed by a disjoint greedy pass gives 132 batches in 15 photos. The remaining scene has no qualifying triple.

Five other centres per photo illustrate placement. The [oracle](../solution/compute.py) tests all nine intersections against the original click set. Exactly one in each row and column is present. Run `python authoring/replay.py PATH_TO/Stacks-2D-Real` from the task root with NumPy and OpenCV to verify [source hashes](source.json), crops, centring examples, disjoint membership and all 792 false crossings. The smallest separation is 0.60096 of the published pitch.

## Could the coordinates alone identify the answer?

[sidecar.py](sidecar.py) enforces the stated separation from examples and candidate taps across the whole photo. Its search finds a feasible set of permutations agreeing on 24/132 batches. Run `python authoring/controls.py` with SciPy, NumPy and OpenCV to score all six permutations by simple appearance rules. The [21 controls](diagnostic.json) include local intensity, chroma, texture and distance to intact examples. The best reaches 56/132. The independent visual trial rechecked overlapping rings in T083, T121 and T130.

## Blind evaluation

One independent GPT-6.3 Astra xhigh trial received the [prompt](../instruction.md) and released assets in a fresh context. Local computation and image inspection were available. Network use was excluded by instruction, with zero web searches.

**132/132 triples and 396/396 taps, reward 1.** Examined enlarged candidate crops and full-photo overlays, enforced the separation rule and cross-checked with local visual classifiers. T083, T121 and T130 were the least certain.

A separate prompt-only run scored 0. The [non-image control](sidecar.py) scored 0 (24/132 scored groups). [Run records](runs.json) include the answer hashes and component scores. [Input hashes](manifest.json) identify the exact trial version. The [visual answer](visual.json), [prompt-only answer](text.json) and [non-image answer](sidecar.json) can be regraded with the submitted verifier.

From the task root run `python authoring/regrade.py`. This uses the task's verifier on copies of the saved answers in a temporary workspace.
