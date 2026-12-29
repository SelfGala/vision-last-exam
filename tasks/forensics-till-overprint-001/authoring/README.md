# Separating two receipts

## Read D02 from both ends

In [the D02 audit sheet](layers/D02.png), the four columns show the upright print, the released mixture, the second impression in place and the reverse bill in reading order. At the bottom of the mixture, 47,619.00 is upside down on a line with no upright partner. Follow its baseline to the left through the overlap. The upright column begins 78,000, 30,000 and 297,490. The reverse receipt opens with 47,619, 30,303 and 34,632. Repeated values count separately.

[All 18 sheets](layers) permit row-by-row comparison. The released task supplies only the mixtures and journal. D01, D04 and D07 have three, four and three distinct price splits compatible with the totals. For the remaining strips arithmetic still leaves the order unresolved.

## Source and construction

The [CORD v2](https://huggingface.co/datasets/naver-clova-ix/cord-v2) test and validation data give printed price fields, text and quadrilaterals. Keep receipts with at least three one-token menu prices, a single numeric subtotal and an exact subtotal check. Require the sequence to occur once. All 36 qualifying receipts enter the task. [Source records](source.json) link split, row, image digest and every field. The [oracle](../solution/compute.py) rebuilds the original top-to-bottom columns from those records.

Centre each photographed field in a slot with a 68 px pitch. Reverse one column, rotate it clockwise by 3.2° and translate by (+10, −8) px. Combine the two density fields using the exponential attenuation in [replay.py](replay.py). From the task root run `python authoring/replay.py PARQUET_DIR` with the two pinned files to check all source annotations and composite pixels. Dependencies are PyArrow, NumPy and OpenCV.

## OCR control

[ocr.json](ocr.json) stores the Windows OCR readings for both directions. Each input was enlarged 2× after alignment. Variant 0 is grayscale and variants 1 through 3 threshold at 100, 160 and 200. Run `python authoring/controls.py` with NumPy and SciPy to enumerate valid splits and minimize digit edit costs by linear assignment. [Results](diagnostic.json) count both individual lines and complete receipts. Arithmetic alone places 29/178 amounts and 1/36 bills. The best OCR result places 54/178 amounts and 4/36 bills.

## Blind evaluation

One independent GPT-6.3 Astra xhigh trial received the [prompt](../instruction.md) and released assets in a fresh context. Local computation and image inspection were available. Network use was excluded by instruction, with zero web searches.

**178/178 line positions and 36/36 bills, reward 1.** Separated the price slots, rotated and deskewed the second layer, enlarged protruding strokes and reconciled both bill totals.

A separate prompt-only run scored 0. The [non-image control](sidecar.py) scored 0 (1/36 scored groups). [Run records](runs.json) include the answer hashes and component scores. [Input hashes](manifest.json) identify the exact trial version. The [visual answer](visual.json), [prompt-only answer](text.json) and [non-image answer](sidecar.json) can be regraded with the submitted verifier.

From the task root run `python authoring/regrade.py`. This uses the task's verifier on copies of the saved answers in a temporary workspace.
