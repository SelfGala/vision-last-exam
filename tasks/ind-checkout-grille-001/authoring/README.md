# Counting through a slatted window

## Two difficult packages

[The comparison sheet](overlap.jpg) shows a catalog example and three released crops for each item. In B21, follow the blue seals and green fronts to separate the three P22 pouches. In B29, a blue P11 spray bottle runs diagonally over a large green packet. It counts once. Removing the closed rows of the grille and stacking the open rows makes the colour bands easier to follow.

Run `python authoring/inspect_baskets.py OUTPUT_DIR` from the task root to overlay the original boxes on all 87 released views. The [visibility check](visibility.json) counts textured or saturated open pixels outside every neighbouring box, taking the weakest instance for each SKU in a view. Overlapping boxes give B21/P22 and B29/P11 a zero on this conservative test. Inspect the shared regions directly in the comparison sheet.

## Three source records per basket

[RPC](https://rpc-dataset.github.io/) gives a category and bounding box for each retail unit. In [the pinned test shard](source.json), group rows by the complete multiset of SKU labels. Keep every group with exactly three views, at least 18 units and at least nine different SKUs. Omit category 180 because of printed faces. The resulting 29 groups contain 541 units across 268 nonzero basket/SKU counts. Some items shift slightly between photographs, others change position substantially.

The catalog contains three crops per SKU from separate lower-count transactions. Resize each basket image to 896 × 896, keep rows whose index modulo 32 is below ten and replace the rest with gray. The [oracle](../solution/compute.py) tallies the three box lists independently and checks exact agreement. Run `python authoring/replay.py PARQUET_FILE` with PyArrow, OpenCV and NumPy to reproduce the groups, catalog, pixels and annotation joins.

## With localization supplied

Run `python authoring/controls.py`. The [seven comparisons](diagnostic.json) grant the true box locations, classify from the catalog, then combine count vectors by their median over the three views. Four SIFT ratio settings and three HSV histogram sizes each recover 0/29 complete baskets. The highest number of correct positive SKU counts is 100/268.

## Blind evaluation

One independent GPT-6.3 Astra xhigh trial received the [prompt](../instruction.md) and released assets in a fresh context. Local computation and image inspection were available. Network use was excluded by instruction, with zero web searches.

**29/29 baskets and 841/841 SKU counts, reward 1.** Stacked the visible strips, compared the packets to the catalog and rechecked each tally across the three arrangements. A second count by marked centers resolved overlapping spray bottles.

A separate prompt-only run scored 0. The [non-image control](sidecar.py) scored 0 (0/29 scored groups). [Run records](runs.json) include the answer hashes and component scores. [Input hashes](manifest.json) identify the exact trial version. The [visual answer](visual.json), [prompt-only answer](text.json) and [non-image answer](sidecar.json) can be regraded with the submitted verifier.

From the task root run `python authoring/regrade.py`. This uses the task's verifier on copies of the saved answers in a temporary workspace.
