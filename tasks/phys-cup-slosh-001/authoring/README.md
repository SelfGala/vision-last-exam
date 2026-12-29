# Two windows into a moving cup

![Simultaneous frames and the cost of exchanging two commands](evidence.png)

M01, M08 and M14 share identical time, x and y acceleration samples. Their vertical drives differ. Even with the correct left and right strips in hand, both pairs in the figure prefer M08 over M01. The recorded choice costs 4.95597 versus 4.96534 for the exchange.

## From colour to motion

Each strip samples the column of water seen through a chord of the cylinder. For each frame, locate the bright-to-dark transition in each column with a bounded cumulative contrast score on blue and green, then take the median height. At a half-radius station the transverse tilt contributes with opposite signs at the two windows. The higher of the front and back intersections contributes to both.

Integrate a damped first lateral mode along both horizontal axes. The vertical drive changes the restoring force through `g + a_z`. For normalized radius 0.5, the projected terms in the two windows are approximately `sqrt(0.75) |x| ± 0.5 y`. Compare the sum and difference at a shared start for each candidate triple. Minimize the total loss using each left strip, right strip and command exactly once.

The reference objective is 34.061153. Excluding each of its 15 triples in turn and solving again gives a best alternative of 34.070525, exchanging M01 and M08. The independent video and command stems determine which assignment is correct.

## What the controls recover

| Control | Correct |
| --- | ---: |
| Thresholded area correlation, best sign and threshold | 8/15 strip pairs |
| Best triple for each left strip independently | 8/15 triples |
| Instantaneous acceleration in place of a driven wave | 5/30 strips |
| Independent height losses, separate start times | 18/30 strips |
| Independent height losses, shared start time | 17/30 strips |
| No vertical drive | 19/30 strips |
| Tilt alone | 24/30 strips |
| Joint reconstruction | 30/30 strips |

The two height-loss controls keep the full dynamics and one-use constraints. They penalize each strip’s height error separately. Comparing the sum and difference instead lets the fit weight tilt and the common rise differently.

The previous 36 settings used tilt and the highest visible crest. Giving that model the true strip pairs and substituting the higher of the two windows for the missing full crest yields 15/15 in 2 settings and 13/15 in 34. A first-dark-pixel measurement also gives 30/30 at two of five thresholds when coupled to the full dynamics and three-way assignment. The main difficulty lies in reconstructing the motion after measurement.

## Capture and evaluation

[Di Leva et al.](https://zenodo.org/records/18800898) recorded each trial with a camera on the robot. The MP4 and trajectory CSV share a stem. All 15 original trials and the 24-frame intervals from [7e38866](https://github.com/SelfGala/vision-last-exam/blob/7e388664d45389c0eae86b8c759021c09a84d0e9/tasks/phys-cup-slosh-001/authoring/source.json) are retained. Resize to 480 × 270 and take rows 32–155 and columns 186–215 or 330–359 inclusive. The three banks were independently shuffled. The input sheets preserve the camera colours, including reflections.

GPT-6.3 Astra xhigh matched all 30 strips in a fresh offline run. It fitted five cylindrical modes and checked the timing of reflections and background motion. A wider development crop also passed. The lower part of that crop contained moving shadows, so all windows now end 10 mm below the resting level. The prompt-only and metadata-only controls recovered 0/30 and 3/30.

## Reproduction

Run from the task root with Python 3.11, NumPy, SciPy and OpenCV.

```sh
python authoring/check.py
python authoring/diagnostic.py
python authoring/evidence.py
python authoring/reconcile.py "SOURCE"
```

The first command checks hashes and replays the saved predictions through the verifier. The next two reproduce the controls and figure. The last command rebuilds the visual inputs and labels from the extracted `Dataset_MUBO_Paper` directory (SOURCE). See [runs.json](runs.json) for the blind trials and [diagnostic.json](diagnostic.json) for the measured comparisons.
