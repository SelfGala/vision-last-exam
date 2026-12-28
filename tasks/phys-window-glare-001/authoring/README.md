# Which patch behind the glass is really brighter?

## Where the decision changes

S08 has reference means 25.65 and 29.52. U01 is a reversal, with observed A minus B equal to −33.95 and measured A minus B equal to +53.48. The local fit predicts +55.62. A reference grid alone reaches 88/116 by averaging four neighbors. The full fit uses 21 as the midpoint between the two allowed regimes.

Measure 11 × 11 patches at four analyzer settings and use the nearby meter readings to fit a local transfer to the reference exposure. In S08 the apparent difference of −145.78 levels shrinks to an estimated −5.73, correctly predicting a tie. Seven spatial bandwidths from 48 to 72 pixels yield all 116 decisions. Every reference label survives each of 81 independent paired shifts of its two patches.

## Source and labels

PolaRGB supplies separate reflection-suppressed photographs. Their 11 × 11 means define each tie below 6 levels or directed difference above 36 levels. The visible calibration readings are disjoint from the scored locations.

Restrict all eight test scenes to the upper 432 rows. Use disjoint grid points over 180 pixels apart, with stable reference neighborhoods and a first-exposure brightness difference between 24 and 66 levels. Stratify by the reference outcome and sample without reusing a location. Scene 05 has no eligible pairs. Deliver the second exposure at four angles for the remaining seven scenes. The independent reference check shifts each center by −3, 0 or +3 pixels on both axes.

[Hugging Face](https://huggingface.co/datasets/Mingde/PolaRGB) · `Mingde/PolaRGB@ea2829b16b02a25183708702b73592577ae9c313` · CC-BY-NC-4.0. See `../NOTICE` for credits and `source.json` for the source records.

## Measurement checks

This collection is conditioned on visible glare and a clear reference outcome. A local calibration using only 45° and 135° also succeeds at a bandwidth of 64 pixels. The difficulty lies in compensating for local glare. The source carries a noncommercial license.

## Independent evaluation

GPT-6.3 Astra xhigh received the prompt and assets in a fresh context with offline instructions (`web_search = 0`). 116/116. The model compared analyzer views and calibrated difficult patches against neighboring meter readings. A global fit gets 105/116. The best single raw angle gets 104/116 even after a threshold sweep.

A separate context received only the ten task prompts. This answer scored 0. Restoring all query IDs in sorted order gives 46/116. On the 100 common IDs the score is 29/100.

`runs.json` records the evaluations. `visual.json` and `text.json` are the answers scored by the verifier. `iterations.json` records all 4 tested versions of this idea, each with one successful visual run.

## Reproduce

From the task root use Python 3.11 with NumPy, SciPy and OpenCV.

```sh
python authoring/check.py
python authoring/diagnostic.py
python authoring/reconcile.py "PATH_TO_SOURCE"
```

The first command checks the frozen inputs and verifier, including both saved predictions. The second reproduces the comparison in `diagnostic.json`. For the last command, set `PATH_TO_SOURCE` to the test directory of Mingde/PolaRGB containing input and gt. The source check reads the public records independently of the visual solver.

To run the solver, copy `environment/assets` to an empty work directory, set `VLE_WORKSPACE_DIR` to that copy and run `python solution/compute.py`. The solver writes `answer.json` there. The verifier compares it with `tests/gt.json`. 1 for all 116 correct A, B or T decisions. Otherwise 0.
