# Separating two receipts

## Read D02 from both ends

The [D02 comparison](layers/D02.png) shows the upright prices, digital overlay, inverted prices and second receipt in reading order. The upside-down 47,619.00 on the bottom line stands alone. The same amount appears again at the top, this time overlapping 78,000. The upright column starts with 78,000, 30,000 and 297,490. The reverse column starts with 47,619, 30,303 and 34,632.

The [18 comparison sheets](layers) separate the source layers for inspection. On D01, D04 and D07 the subtotals allow three, four and three different splits of the pooled prices respectively. Even a unique split leaves the line order open.

## Building the overlays from photographed prices

The [CORD v2](https://huggingface.co/datasets/naver-clova-ix/cord-v2) test and validation data give printed price fields, text and quadrilaterals. Keep receipts with at least three one-token menu prices, a single numeric subtotal and an exact subtotal check. Require the sequence to occur once. All 36 qualifying receipts enter the task. [Source records](source.json) link split, row, image digest and every field. The [oracle](../solution/compute.py) rebuilds the original top-to-bottom columns from those records.

Centre each photographed field in a slot with a 68 px pitch. Reverse one column, rotate it clockwise by 3.2° and translate by (+10, −8) px. For upright and inverted fields a and b, [replay.py](replay.py) computes `round(251 exp(−1.55a − 1.29b))` at each pixel. From the task root run `python authoring/replay.py PARQUET_DIR` with the two pinned files to check all source annotations and composite pixels. Dependencies are PyArrow, NumPy and OpenCV.

## OCR control

[ocr.json](ocr.json) stores the Windows OCR readings for both directions. Each input was enlarged 2× after alignment. Variant 0 is grayscale and variants 1 through 3 threshold at 100, 160 and 200. Run `python authoring/controls.py` with NumPy and SciPy to enumerate valid splits and minimize digit edit costs by linear assignment. [Results](diagnostic.json) count both individual lines and complete receipts. Arithmetic alone places 29/178 amounts and 1/36 bills. The best OCR result places 54/178 amounts and 4/36 bills.

### D04 gives four ways to balance the books

Read the upright column from top to bottom on the [D04 sheet](layers/D04.png). The strongest OCR control puts two amounts from the other receipt into this column. Both candidate columns have five entries and add up to 250,909 rupiah.

| Upright D04 | Row 1 | Row 2 | Row 3 | Row 4 | Row 5 |
|---|---:|---:|---:|---:|---:|
| Photograph | 29,091 | 42,727 | 19,091 | 60,909 | 99,091 |
| Grayscale OCR and assignment | 19,091 | 25,000 | 42,727 | 65,000 | 99,091 |

The reverse subtotal is 238,000 in both assignments. Inspect the alternative order from the task root with

```python
from authoring.controls import run

report, predictions = run()
print(report["partitions"]["D04"], predictions["grayscale"]["D04U"])
```

## Blind runs and controls

GPT-6.3 Astra [High](high.json) and [xhigh](visual.json) each recovered **36/36 receipts** (`reward = 1`). Each received the [instructions](../instruction.md) and released assets in a fresh context with local tools and a no-network instruction. High flagged several faint digits on D13R. The xhigh run separated the slots and used the strokes extending beyond the opposite layer. Both recovered all 178 line positions.

| Control | Correct receipts | Reward |
|---|---:|---:|
| [Prompt only](text.json) · Guessing amounts and row counts | 0/36 | 0 |
| [Metadata only](sidecar.json) · Choosing the first subtotal-compatible split of each journal | 1/36 | 0 |

From the task root, `python authoring/regrade.py` checks the [input hashes](manifest.json) and replays the four [saved answers](runs.json) through the verifier.
