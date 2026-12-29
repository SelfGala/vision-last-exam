# A straight pull through a pile of fasteners

## Pulling F14 in opposite directions

[Two directions on B23](directions.jpg) start from the same position of F14. The broad head is at the upper right. The yellow band shows the sweep. All shaft arrows point to the tip.

- M249 pulls toward the head, up and right. The corridor crosses F08, the nearly vertical F06 and the long nail F01. The local catalog search misses F06.
- M087 pulls toward the tip, down and left. Only F07 blocks the path.

For 69 of the 105 objects tested in both directions, reversing the pull changes the answer. [M329](pull.jpg) shows why initial overlaps count. Run `python authoring/inspect_pull.py M249 preview.jpg` from the task root with any move ID.

On a bidirectional test, a single error can change two lists. On B03 the local search places F08 in the tipward path of F03. The source poses put it in the headward path.

| Move | Leading end | [Local search](search.json) | [Source geometry](../tests/gt.json) |
|---|---|---|---|
| M018 | Head | Clear | F08 |
| M044 | Tip | F08 | Clear |

To inspect either sweep, run `python authoring/inspect_pull.py M018 M018.jpg` or substitute M044.

## Source poses and geometry

[MVTec Screws V1.0](https://www.mvtec.com/research-teaching/datasets/mvtec-screws) gives the centre, orientation and category of every part. The sensor coordinates in its COCO data use the upper left pixel corner as origin. A positive angle points above the horizontal. The 13 catalog crops come from the training split. Gauge sizes are training medians rounded to the nearest five sensor pixels. Families 7, 9, 10 and 11 and the short parts below 120 px use disks. The [source index](source.json) maps all 591 tray parts to their original annotation IDs.

As a capsule moves along its axis, its trailing endpoint traces a ray. The swept area extends one capsule radius on either side of the ray and around its origin. In pull coordinates, the closest approach to another segment is a crossing, the distance from a segment endpoint to the ray, or the distance from the ray origin to the segment. The [oracle](../solution/geometry.py) subtracts both radii and includes each nonpositive gap.

## Measurement margin

A 6 px centre error per part changes relative position by at most 12 px. Write D for centre separation, h for the stationary part's half segment length and α, β for the allowed axis errors. Rotating the pull frame moves that segment by at most 2(D + h) sin(α/2). Rotating the stationary axis adds at most 2h sin(β/2). The sum with 12 bounds the possible change in the gap.

Testing both directions of every long screw or nail in 60 photographs yields 363 qualifying pulls in 53 photographs, including 226 clear pulls and 137 obstructed ones. A pull qualifies when every absolute gap exceeds its [error bound](bounds.json), computed from the source annotations. The smallest margin left after subtracting the bound is 0.211106 sensor pixels on M245.

## Reproduction

Run `python authoring/replay.py PATH_TO/mvtec_screws_v1.0.tar.gz` with NumPy and OpenCV to verify the archive, all training sizes, catalog crops, test photographs, oriented boxes, anchors and eligibility over the complete split. Run `python authoring/controls.py` to reproduce [the image-based comparisons](diagnostic.json).

## How head direction affects the result

Starting at the supplied anchors, normalized grayscale catalog matching in 6° steps gets 234/363 complete lists. The [local search](search.py) tries a 3 × 3 centre grid over families and directions, refines at 1° steps with two successively smaller grids, then applies the same collision rule. It gets 288/363, including 83/137 obstructed and 205/226 clear pulls. Run `python authoring/search.py result.json` and compare with [the saved output](search.json).

Holding the clearance calculation fixed isolates the effect of the supplied pose information.

| Pose information supplied to the matcher | 6° search | 1° search |
|---|---:|---:|
| Centres and families | 351/363 | 355/363 |
| Centres, families and head directions | 363/363 | 363/363 |

These two comparisons use source annotations as extra inputs. With all three quantities supplied, a thresholded major-axis fit still reaches only 273/363 at best.

## Blind runs and controls

GPT-6.3 Astra [High](high.json) and [xhigh](visual.json) each recovered **363/363 complete obstruction lists** (`reward = 1`). Each received the [instructions](../instruction.md) and released assets in a fresh context with local tools and a no-network instruction. High checked 3,628 distances with a second calculation. The xhigh run recovered 591 poses and found 201 contacts across the 137 blocked pulls.

| Control | Correct complete obstruction lists | Reward |
|---|---:|---:|
| [Prompt only](text.json) · Calling every pull clear | 226/363 | 0 |
| [Metadata only](sidecar.json) · Using the published anchors with a common horizontal axis | 139/363 | 0 |

From the task root, `python authoring/regrade.py` checks the [input hashes](manifest.json) and replays the four [saved answers](runs.json) through the verifier.
