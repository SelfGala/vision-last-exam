# Which sleeves moved together?

## The two uncertain takes

In `Give03` each of the eight mean vertical displacements is below 0.14 px in magnitude. The receiving sleeve has a much larger drift. To compare the *timing* of the fluctuations, mirror the receiver, remove the outer 40 columns and average vertical optical flow inside the upper dark fabric. Center and normalize each eight-sample trace. `controls.py` prints the traces and the correlations below.

| Giver | Take04 | Take06 |
|---|---:|---:|
| Give03 | 0.585192 | **0.832087** |
| Give06 | **0.695013** | 0.103605 |

The blind answer traded these two receivers. Over all 720 assignments it ranks 25th at 3.979213. The winner scores 4.817515. The closest alternative, 4.775447, exchanges Give02 and Give05.

All five flow settings give the same winner. Reversing the order of the receiver's velocity samples gives 1/6. Shifting those samples by one step without wrapping gives 2/6 or 4/6. Omitting the first transition gives 4/6. Omitting any other single transition preserves all six matches. The short, synchronous changes carry information beyond the mean pose.

## Recover the pairing without estimating motion

The [bimanual handover dataset](https://zenodo.org/records/7767535) provides `Kinect_1` video and `OptiTrack_Global_Frame` motion capture in `P11_P12`. Each of the six pairs has a distinct source hash. Match identical hashes and first frames in `source.json`. For instance, `Give03` and `Take06` come from frames 35–43 of the same take, indexed from zero.

To reproduce the window, locate the first and last 120 Hz data rows marked `transfer` for both actors. Divide the sum of their indices by eight and round to the nearest 30 fps frame, with ties to even. Keep the four exposures on either side as well. Using identical source frames on the two sides fixes the pairing regardless of where the transfer boundary falls.

The crops start at x = 585 and 1058, y = 185, with width 178 and height 230. Average the color channels, soften bright background regions with the dark-clothing mask in `check.py`, retain the top 154 rows, blur at σ = 3 px and quantize to steps of 8. The silent FFV1 clips use the original timing. Earlier pilots with more room detail or compression cues were solved. These six takes were screened for coupled motion and shuffled again after filtering.

## Blind checks

- **With media.** A fresh GPT-6.3 Astra xhigh agent received only the released question, media and local analysis tools. The model followed markers, edges and intensity changes and got 4/6 pairs. It swapped the receivers for Give03 and Give06. The valid answer in `blind.json` scores **0**.
- **Question only.** A separate GPT-6.3 Astra xhigh agent received the text of seven questions together, without media, keys or feedback. For this question it chose a guessed permutation (4/6 correct). Its valid answer in `text_only.json` scores **0**.
- **Ordering controls.** All 12 predictions using both directions and every cyclic shift of the listed order score **0**. Uniform odds are 1/720.

Both agents worked offline by instruction (`web_search = 0`, zero reported network calls). `inputs.json` fixes the prompt and media hashes.

## Reproduce

From the task directory with Python 3.11, NumPy, SciPy and OpenCV, the first command uses only the released assets. The others check the source mapping, controls and verifier.

```sh
python solution/solver.py environment/assets
python authoring/check.py
python authoring/controls.py
python authoring/test_predictions.py
```

This optional check uses the six original Kinect recordings and motion capture CSV files to reconstruct both sides of every exposure.

```sh
python authoring/check.py /path/to/P11_P12
```
