# Flank wear under reflected light

## Two bright corners

[Compare T03-X01 and T03-X06](comparison.jpg). The small reflection on the right appears in both photographs. On X01 a dark triangular land reaches much farther down the flank. The operator measured maximum widths of 0.57 mm on X01 and 0.28 mm on X06. The recorded areas are 0.07 and 0.03 mm². Those pairs identify C05 and C02 in tray T03.

The eight examples show which boundary the operator used on a CNMG insert, including the exclusion of the 0.4 mm nose. Estimate the deepest perpendicular extent and the area enclosed between the unworn edge and the scraped boundary. Use the tray constraint to resolve a doubtful width with the footprint. At the given scales the stated minimum separation corresponds to at least 36 px in width or about 5,500 px² in area.

## From microscope records to inspection cards

[The source](https://doi.org/10.5281/zenodo.19239342) pairs specimen identifiers in the measurement CSV with three views of each measured flank. The unmarked image supplies the task photograph. The other two show the [operator’s measurement marks](marks). From the task root, run `python authoring/inspect_wear.py OUTPUT_DIR` to draw them over each released image.

All 82 complete triplets are present. Series 11 and 38 plus insert 17A supply the eight calibration pairs. The remaining 74 are placed in nine trays. Order the records by the number of close neighbours in measurement space. Place each record in the shortest compatible tray, opening another as needed. Two cards conflict if their widths differ by less than 0.20 mm and their areas by less than 0.17 mm². The [oracle](../solution/compute.py) joins the independent records to the unique measured pairs within the specified trays.

Run `python authoring/replay.py ZENODO_DIR` with `images.zip` and `Measurements and classification.csv` to verify the [source hashes](source.json), measurements, crops, strokes and separations. It uses NumPy and OpenCV.

## Classical controls

Run `python authoring/controls.py` with NumPy, OpenCV and SciPy. The [106 settings](diagnostic.json) include component and intensity measurements followed by one-to-one assignment. Height alone peaks at 37/74 and area alone at 42/74. Using both reaches 52/74. Ridge regression trained on the eight examples reaches 44/74. All controls match cards within the supplied trays.

### What goes wrong on tray T03

At 180 pixels per millimetre, the recorded widths on X01 and X06 span about 103 and 50 pixels. In the [marked views](comparison.jpg), trace the green line from the working edge down the dark triangular patch. The bright reflection occupies only a small part of that patch.

The highest-scoring joint threshold control uses an intensity of 190 and a 21 × 21 closing kernel. For X01 it estimates 2.061 mm and 0.217 mm², assigning C07. That error displaces two more cards in the same tray.

| Photograph | Assigned by the control | Operator record |
|---|---|---|
| X01 | C07 | C05 |
| X02 | C05 | C04 |
| X07 | C04 | C07 |

The other five T03 assignments agree. To reproduce these three assignments with the same [measurement routine](controls.py), run the following from the task root.

```python
import numpy as np
from scipy.optimize import linear_sum_assignment
from authoring.controls import A, D, cv, feature, gold

cards = D["cards"]["T03"]
ids = sorted(k for k in D["specimens"] if k.startswith("T03-"))
estimates = []
for k in ids:
    image = cv.imread(str(A / "specimens" / (k + ".jpg")))
    features, _ = feature(image, D["specimens"][k])
    estimates.append(features["190_21"][:2])
delta = np.array(estimates)[:, None] - np.array(list(cards.values())) / 100
rows, cols = linear_sum_assignment((delta ** 2).sum(axis=2))
for i, j in zip(rows, cols):
    choice = list(cards)[j]
    if choice != gold[ids[i]]:
        print(ids[i], choice, gold[ids[i]])
```

## Blind runs and controls

GPT-6.3 Astra [High](high.json) and [xhigh](visual.json) each recovered **74/74 card assignments** (`reward = 1`). Each received the [instructions](../instruction.md) and released assets in a fresh context with local tools and a no-network instruction. High identified two narrow chips in the third tray as the hardest to judge. The xhigh run measured the two dimensions and assigned the cards jointly in each tray.

| Control | Correct card assignments | Reward |
|---|---:|---:|
| [Prompt only](text.json) · Pairing specimens and cards by number | 7/74 | 0 |
| [Metadata only](sidecar.json) · Ordering photographs by scale and cards by reported dimensions | 7/74 | 0 |

From the task root, `python authoring/regrade.py` checks the [input hashes](manifest.json) and replays the four [saved answers](runs.json) through the verifier.
