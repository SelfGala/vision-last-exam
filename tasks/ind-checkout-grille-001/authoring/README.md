# Counting through a slatted window

## Three pouches in B21 and one spray bottle in B29

[The comparison sheet](overlap.jpg) shows a catalog example and three released crops for each item. In B21, follow the blue seals and green fronts to separate the three P22 pouches. In B29, a blue P11 spray bottle runs diagonally over a large green packet. It counts once. Removing the closed rows of the grille and stacking the open rows makes the colour bands easier to follow.

Run `python authoring/inspect_baskets.py OUTPUT_DIR` from the task root to overlay the source boxes on all 87 views. The [visibility check](visibility.json) counts textured or saturated pixels in open rows outside neighbouring boxes. In all three arrangements, one P22 pouch in B21 and the P11 bottle in B29 have zero such pixels. Their visible features lie in the overlap regions shown above.

## Three source records per basket

[RPC](https://rpc-dataset.github.io/) gives a category and bounding box for each retail unit. In [the pinned test shard](source.json), group rows by the complete multiset of SKU labels. Keep every group with exactly three views, at least 18 units and at least nine different SKUs. Omit category 180 because of printed faces. The resulting 29 groups contain 541 units across 268 nonzero basket/SKU counts. The three views can differ by a small shift or a complete rearrangement.

The catalog contains three crops per SKU from separate lower-count transactions. Resize each basket image to 896 × 896, keep rows whose index modulo 32 is below ten and replace the rest with gray. The [oracle](../solution/compute.py) tallies the three box lists independently and checks exact agreement. Run `python authoring/replay.py PARQUET_FILE` with PyArrow, OpenCV and NumPy to reproduce the groups, catalog, pixels and annotation joins.

## Matching with known box locations

Run `python authoring/controls.py`. The [seven controls](diagnostic.json) use the source boxes, classify each item from the catalog and take the median count for each SKU across views. Four SIFT ratio settings and three HSV histogram sizes each recover 0/29 complete baskets. The highest number of correct positive SKU counts is 100/268.

### What the median count preserves

The strongest control for nonzero counts uses 16 hue bins. The table shows its individual tallies before taking the median. All three photographs of each basket have the same source count.

| Basket and SKU | View a | View b | View c | Median | Source |
|---|---:|---:|---:|---:|---:|
| B21 · P22 | 4 | 3 | 4 | 4 | 3 |
| B29 · P11 | 0 | 0 | 0 | 0 | 1 |

For B21 the classifier finds the three pouches in every view and adds a fourth in two. On the diagonal bottle in B29, the same source label receives three different predictions, P26, P19 and P15. The [source boxes](source.json) and [catalog comparison](overlap.jpg) locate the packages. The following prints the count for each view and the labels assigned inside the target boxes. Run it from the task root.

```python
import numpy as np
from authoring.controls import D, source, cropboxes, histogram, read

tiles = [tile for path in sorted((D / "catalog").glob("*.jpg"))
         for tile in np.split(read(path), 3, axis=1)]
catalog = np.array([histogram(tile, 16) for tile in tiles])
for basket, sku in [("B21", "P22"), ("B29", "P11")]:
    for view in "abc":
        key = basket + "_" + view
        frame = source["views"][key]
        predicted = []
        for box in cropboxes(key, frame):
            match = np.argmax(catalog @ histogram(box, 16))
            predicted.append(f"P{1 + match // 3:02d}")
        inside = [p for p, o in zip(predicted, frame["objects"]) if o["id"] == sku]
        print(key, predicted.count(sku), inside)
```

## Blind runs and controls

GPT-6.3 Astra [High](high.json) and [xhigh](visual.json) each recovered **29/29 baskets** (`reward = 1`). Each received the [instructions](../instruction.md) and released assets in a fresh context with local tools and a no-network instruction. High counted 541 units across the 29 groups. The xhigh run stacked the visible rows, then marked bottle centres to check the count. Each recovered all 841 basket and SKU entries.

| Control | Correct baskets | Reward |
|---|---:|---:|
| [Prompt only](text.json) · Sampling four to nine products per basket | 0/29 | 0 |
| [Metadata only](sidecar.json) · Predicting one of each product in every basket | 0/29 | 0 |

From the task root, `python authoring/regrade.py` checks the [input hashes](manifest.json) and replays the four [saved answers](runs.json) through the verifier.
