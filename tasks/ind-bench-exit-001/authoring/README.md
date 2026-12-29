# A straight pull through a pile of fasteners

## Reverse one pull

[Two directions on B23](directions.jpg) start from the same position of F14. The broad head is at the upper right. The yellow band shows the sweep. All shaft arrows point to the tip.

- M249 heads up and right. The first small nut F08, the nearly vertical F06 and the long nail F01 all intersect the corridor. The local catalog search misses F06.
- M087 heads down and left. Only the large nut F07 is in the way.

For 69 of the 105 objects tested in both directions, reversing the pull changes the answer. [M329](pull.jpg) shows why initial overlaps count. Run `python authoring/inspect_pull.py M249 preview.jpg` from the task root with any move ID.

## Source poses and geometry

[MVTec Screws V1.0](https://www.mvtec.com/research-teaching/datasets/mvtec-screws) gives the centre, orientation and category of every part. The sensor coordinates in its COCO data use the upper left pixel corner as origin. A positive angle points above the horizontal. The 13 catalog crops come from the training split. Gauge sizes are training medians rounded to the nearest five sensor pixels. Families 7, 9, 10 and 11 and the short parts below 120 px use disks. The [source index](source.json) maps all 591 tray parts to their original annotation IDs.

A translating capsule sweeps the radius neighbourhood of a ray starting at its trailing centreline endpoint. In pull coordinates, the closest approach to another segment is a crossing, the distance from a segment endpoint to the ray, or the distance from the ray origin to the segment. The [oracle](../solution/geometry.py) subtracts both radii and includes each nonpositive gap.

## Measurement margin

A 6 px centre error per part changes relative position by at most 12 px. Write D for centre separation, h for the stationary part's half segment length and α, β for the allowed axis errors. Rotating the pull frame moves that segment by at most 2(D + h) sin(α/2). Rotating the stationary axis adds at most 2h sin(β/2). The sum with 12 bounds the possible change in the gap.

Enumerate both directions of every long screw or nail in the 60 test photographs. Retain a pull when every absolute gap exceeds its bound. The resulting [margins](bounds.json) cover 363 pulls in 53 photographs, including 226 clear pulls and 137 obstructed ones. This selection uses the independent oriented boxes before any image-based predictions.

## Reproduction

Run `python authoring/replay.py PATH_TO/mvtec_screws_v1.0.tar.gz` with NumPy and OpenCV to verify the archive, all training sizes, catalog crops, test photographs, oriented boxes, anchors and eligibility over the complete split. Run `python authoring/controls.py` to reproduce [the image-based comparisons](diagnostic.json).

## Which information matters?

Starting at the supplied anchors, normalized grayscale catalog matching in 6° steps gets 234/363 complete lists. The [local search](search.py) tries a 3 × 3 centre grid over families and directions, refines at 1° steps with two successively smaller grids, then applies the same collision rule. It gets 288/363, including 83/137 obstructed and 205/226 clear pulls. Run `python authoring/search.py result.json` and compare with [the saved output](search.json).

To isolate the visual step, give the matcher the true centres and object families. It reaches 351/363 at 6° and 355/363 at 1°. Correct its head versus tip choices too and it reaches 363/363 at both spacings. A thresholded major-axis fit with all three hints reaches at most 273/363. Only the catalog, photographs, coarse anchors and pull specifications are available to the agent.

## Blind evaluation

One independent GPT-6.3 Astra xhigh trial received the [prompt](../instruction.md) and released assets in a fresh context. Local computation and image inspection were available. Network use was excluded by instruction, with zero web searches.

**363/363 complete lists, including 137/137 obstructed pulls, reward 1.** Estimated shape and pose for 591 parts and checked the swept clearances with two distance calculations. The predictions contain 226 clear pulls and 201 contacts across the remaining 137.

A separate prompt-only run scored 0. The [non-image control](sidecar.py) scored 0 (139/363 scored groups). [Run records](runs.json) include the answer hashes and component scores. [Input hashes](manifest.json) identify the exact trial version. The [visual answer](visual.json), [prompt-only answer](text.json) and [non-image answer](sidecar.json) can be regraded with the submitted verifier.

From the task root run `python authoring/regrade.py`. This uses the task's verifier on copies of the saved answers in a temporary workspace.
