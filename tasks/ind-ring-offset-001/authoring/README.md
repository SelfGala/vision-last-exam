# Reading the programmed offset after contact

## Two records for the command

The [Franka Emika Panda insertion dataset](https://zenodo.org/records/6364950) includes a photograph and a commanded position log for each attempt. The directory names give the nominal offsets, in millimeters. For an independent calculation within the robot log, take commanded X and Y at the first minimum of commanded Z in `x_ref_*.csv`. Subtract the componentwise median within a slot and round to millimeters. This recovers all 26 labels using the selected trials alone.

| Slot | Role | Trials checked using all repetitions | Largest distance to an integer on either axis |
|---|---|---:|---:|
| 1 | Calibration | 75/75 | 0.09 mm |
| 3 | Query | 75/75 | 0.07 mm |

The full-slot check uses each slot's 75-trial median. A 0.5 mm change would be needed to cross the nearest rounding boundary from an integer. The 150 checks concern the robot commands. The visual task uses 26 images.

We screened slot and trial combinations for a recoverable example. The selection rule for both slots is the second photograph in timestamp order in every command directory. Keep rows 146–221 and columns 80–159 inclusive, at native scale and color. `source.json` records the image hashes, archive members, reference rows and XYZ values.

## What distinguishes the commands?

Subtract each slot's mean image, remove the scalar mean of each residual and normalize the residual to unit length. Compute squared Euclidean distances between the 13 queries and 13 references. Independent nearest neighbors give 7/13, so use the stated one-to-one constraint to minimize total distance.

To find the closest competitor, forbid each winning pair in turn and solve the assignment again. Every alternative omits at least one winning pair. The minimum over these exclusions is the runner-up.

| Pixels used | Correct | Best cost | Next cost |
|---|---:|---:|---:|
| All | 13/13 | 6.646212 | 6.648627 |
| Central disk, radius 28 px | 13/13 | 6.621060 | 6.635817 |
| Outside radius 30 px | 3/13 | 21.971120 | 22.003422 |

The full-image runner-up trades `Shot01` and `Shot02`, adjacent Y offsets. Grayscale alone and each of four side trims in color preserve all answers. Combining grayscale with a five-column trim exchanges this same pair.

## Where the blind trial differed

The submitted assignment costs 7.123084. It trades `Shot08` (X+1) with `Shot12` (Y−1), and `Shot09` (aligned) with `Shot11` (X−1). These are different from the closest competing pair. A pilot with the gripper in frame was solved. The final crop omits that cue and uses a new test selection and order.

## Blind checks

- **With media.** A fresh GPT-6.3 Astra xhigh agent received only the released question, media and local analysis tools. The model compared tilt, edges and apparent shifts. It recovered 9/13 commands and interchanged two pairs among the aligned and 1 mm trials. The valid answer in `blind.json` scores **0**.
- **Question only.** A separate GPT-6.3 Astra xhigh agent received the text of seven questions together, without media, keys or feedback. For this question it chose the list of commands in prompt order (0/13 correct). Its valid answer in `text_only.json` scores **0**.
- **Ordering controls.** All 26 predictions using both directions and every cyclic shift of the listed order score **0**. Uniform odds are 1/13!.

Both agents worked offline by instruction (`web_search = 0`, zero reported network calls). `inputs.json` fixes the prompt and media hashes.

## Reproduce

From the task directory with Python 3.11, NumPy, SciPy and OpenCV, the first command uses only the released assets. The others check the source mapping, controls and verifier.

```sh
python solution/solver.py environment/assets
python authoring/check.py
python authoring/controls.py
python authoring/test_predictions.py
```

The optional archive check reproduces each crop and checks the 150 reference poses.

```sh
python authoring/check.py /path/to/insertion-dataset.zip
```
