# Flank wear under reflected light

## Two bright corners

[Compare T03-X01 and T03-X06](comparison.jpg). The small reflection on the right appears in both photographs. On X01 a dark triangular land reaches much farther down the flank. The operator's maximum-width strokes delimit 0.57 mm for X01 and 0.28 mm for X06. The recorded areas are 0.07 and 0.03 mm². Those pairs identify C05 and C02 in tray T03.

The eight examples show which boundary the operator used on a CNMG insert, including the exclusion of the 0.4 mm nose. Estimate the deepest perpendicular extent and the area enclosed between the unworn edge and the scraped boundary. Use the tray constraint to resolve a doubtful width with the footprint. At the given scales the stated minimum separation corresponds to at least 36 px in width or about 5,500 px² in area.

## Measurement trail

[The source](https://doi.org/10.5281/zenodo.19239342) pairs specimen identifiers in the measurement CSV with three views of each measured flank. The unmarked image supplies the task photograph. The other two furnish the [operator strokes](marks) used for audit. From the task root, run `python authoring/inspect_wear.py OUTPUT_DIR` to draw them over each released image.

All 82 complete triplets are present. Series 11 and 38 plus insert 17A supply the eight calibration pairs. The remaining 74 are placed in nine trays. Order the records by the number of close neighbours in measurement space. Place each record in the shortest compatible tray, opening another as needed. A conflict means both width difference below 0.20 mm and area difference below 0.17 mm². The [oracle](../solution/compute.py) joins the independent records to the unique measured pairs within the specified trays.

Run `python authoring/replay.py ZENODO_DIR` with `images.zip` and `Measurements and classification.csv` to verify the [source hashes](source.json), measurements, crops, strokes and separations. It uses NumPy and OpenCV.

## Classical controls

Run `python authoring/controls.py` with NumPy, OpenCV and SciPy. The [106 settings](diagnostic.json) include component and intensity measurements followed by one-to-one assignment. Height alone peaks at 37/74 and area alone at 42/74. Using both reaches 52/74. Ridge regression trained on the eight examples reaches 44/74. Each control has the correct tray and all of its cards.

## Blind evaluation

One independent GPT-6.3 Astra xhigh trial received the [prompt](../instruction.md) and released assets in a fresh context. Local computation and image inspection were available. Network use was excluded by instruction, with zero web searches.

**74/74 card assignments, reward 1.** Calibrated the measurement convention on eight traces, estimated wear boundaries and measured width and area. Used a global assignment within each tray.

A separate prompt-only run scored 0. The [non-image control](sidecar.py) scored 0 (7/74 scored groups). [Run records](runs.json) include the answer hashes and component scores. [Input hashes](manifest.json) identify the exact trial version. The [visual answer](visual.json), [prompt-only answer](text.json) and [non-image answer](sidecar.json) can be regraded with the submitted verifier.

From the task root run `python authoring/regrade.py`. This uses the task's verifier on copies of the saved answers in a temporary workspace.
