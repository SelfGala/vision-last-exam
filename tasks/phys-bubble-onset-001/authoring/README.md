# Measuring the rupture after the first frames are removed

## Measure the hidden event in the complete video

The [schlieren recording](https://zenodo.org/records/16570932) is `V7.avi`, with 398 exposures indexed from zero. For every image and for the hidden measurement use the same single channel, `frame[:, :, 0]` from OpenCV's BGR decoder. Convert to signed integers before subtracting consecutive frames.

| Source index | Observation |
|---|---|
| 263 | Intact image supplied as `before.png` |
| 264–272 | Zero pixels brighten by more than 35 levels in rows 386–431 |
| 273 | 34 pixels pass the threshold, exceeding the required 20. Median column 140 |
| 285–292 | The eight public rim images, in order |

The measured answer is **column 140, age 285 − 273 = 12**. `source.json` lists the qualifying pixel coordinates and signed changes. As a separate check, requiring 15 pixels at each of six thresholds from 25 to 40 gives the same onset and median. The camera event is defined in exposures, so playback speed never enters the calculation.

## Estimate from the nine public images

1. Fit a circle to the intact outline. Its center is (156.68, 313.12), radius 134.25 px. The dark surface begins at row 417.
2. Fit the two sloping rim traces with a shared slope in each exposure. In a side view of a nearly spherical film, approximate the direction back to the opening by the normal to these traces. For median slope `m`, the horizontal projection is `cx − R m / sqrt(1 + m²)`. This gives 142.44 px.
3. Convert the upper trace's height at the center column into an angle `acos((y − cy) / R)`. Fit a constant angular speed over the eight exposures, about 0.0617 rad per interval. Extrapolating to the contact angle gives 11.55 intervals. Rounding once gives **(142, 12)**.

Ignoring tilt gives column 157. A straight line in image height gives 9.84 intervals. Both miss their respective tolerances.

## How sensitive is the estimate?

| Change | Result |
|---|---|
| Fit each rim exposure separately | Columns 139.99–144.18, a 4.19 px spread |
| Omit one exposure, preserving the time indices | Columns 141.41–143.47 and ages 11.42–11.68 |
| Shift the contact row by one pixel | Ages 11.36–11.74 |
| Five intensity thresholds × three fitting widths | All 15 pass. Rounded pairs are (141, 11), (142, 12) and (143, 12) |
| Start the eight-frame window at indices 281–289 in the source | All nine overlapping windows predict onset 273 or 274 and columns 139.70–143.66 |

These measurements support the five-pixel spatial allowance and one exposure of timing uncertainty for this event. The last row varies the cut of the same rupture. `controls.py` keeps the estimator fixed for all nine cuts.

## Blind checks

- **With media.** A fresh GPT-6.3 Astra xhigh agent received only the released question, media and local analysis tools. The model tracked the rim and returned (112, 13). Its time estimate passes, but it missed the horizontal coordinate by 28 pixels. The valid answer in `blind.json` scores **0**.
- **Question only.** A separate GPT-6.3 Astra xhigh agent received the text of seven questions together, without media, keys or feedback. For this question it chose the image center and the middle of the time range, (176, 18). Its valid answer in `text_only.json` scores **0**.
- **Ordering controls.** All 6 predictions using the two central columns at three time quartiles score **0**. A uniform guess can hit at most 33 of 12,320 pairs (0.268%).

Both agents worked offline by instruction (`web_search = 0`, zero reported network calls). `inputs.json` fixes the prompt and media hashes.

## Reproduce

From the task directory with Python 3.11, NumPy, SciPy and OpenCV, the first command uses only the released assets. The others check the source mapping, controls and verifier.

```sh
python solution/solver.py environment/assets
python authoring/check.py
python authoring/controls.py
python authoring/test_predictions.py
```

The first command reconstructs all nine images and the withheld trigger. The second shifts the viewing window.

```sh
python authoring/check.py /path/to/V7.avi
python authoring/controls.py /path/to/V7.avi
```
