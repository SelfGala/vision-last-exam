# Where is the invisible ink when the paper bends?

## Where the decision changes

Q20_r6_c7 lies well away from the visible ticks. Interpolating between the observed edges gives 8.73 mm error there, with 168 of 180 points inside tolerance and an overall RMS of 2.92 mm. The surface fit keeps both directions of the grid close to the measured material spacing. A plane has a worst error of 46.85 mm. The largest error of the surface fit is 3.35 mm at Q13_r6_c11.

Match the printed ticks and rectangle in both views, triangulate the rim and use the reference ink grid to register material coordinates. Fit a smooth surface that preserves measured distances along the sheet. On all 180 withheld points the maximum error is 3.36 mm or less and RMS is 1.21 mm or less, inside the 5 and 2 mm limits. Direct border interpolation misses the middle of Q20 by 8.73 mm.

## Source and labels

The DOT release provides UV images and measured 3D coordinates for P01. Frame 1 fixes the reference. The answers come from nine interior intersections in each of 20 other frames.

Use frame 1 for calibration, then every 90th frame from 91 through 1711 plus frame 1799. Camera 1 and 3 supply grayscale crops with adjusted projections. Rows 3, 6 and 9 crossed with columns 3, 7 and 11 give the nine targets per frame. The source check reads coordinates/3d and verifies the raw photos and separate UV frame by hash.

[George Mason University Dataverse](https://doi.org/10.13021/ORC2020/XXLVXM) · `10.13021/ORC2020/XXLVXM P01-10.zip v29.0` · CC0-1.0. See `../NOTICE` for credits and `source.json` for the source records.

## Measurement checks

This is another use of DOT. The paired cameras and measured surface geometry are central to the question. Nearly inextensible motion is a model of this particular sheet. The error bounds refer to the sampled locations on the captured bends.

The additional fits include a control given the true rim. See `controls.json`.

## Independent evaluation

GPT-6.3 Astra xhigh received the prompt and assets in a fresh context with offline instructions (`web_search = 0`). 180/180 within 5 mm, maximum 2.01 mm and RMS 0.58 mm. The model used the edge ticks, stereo geometry, paper texture and surface distances. Fitting each view with a plane gets only 47 points within 5 mm.

A separate context received only the ten task prompts. This answer scored 0.

`runs.json` records the evaluations. `visual.json` and `text.json` are the answers scored by the verifier.

## Reproduce

From the task root use Python 3.11 with NumPy, SciPy and OpenCV.

```sh
python authoring/check.py
python authoring/diagnostic.py
python authoring/reconcile.py "PATH_TO_SOURCE"
```

The first command checks the frozen inputs and verifier, including both saved predictions. The second reproduces the comparison in `diagnostic.json`. For the last command, set `PATH_TO_SOURCE` to the extracted P01 directory containing coordinates and images. The source check reads the public records independently of the visual solver.

To run the solver, copy `environment/assets` to an empty work directory, set `VLE_WORKSPACE_DIR` to that copy and run `python solution/compute.py`. The solver writes `answer.json` there. The verifier compares it with `tests/gt.json`. 1 for all 180 points in range with maximum 3D error at most 5 mm and RMS error at most 2 mm. Otherwise 0.
