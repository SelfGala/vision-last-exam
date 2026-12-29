# When a good footprint match picks the wrong walker

![The same four left feet beside the spatial and recorded partners](cycle.png)

The spatial control pairs L45 with R01. At 610 ms the mean normalized load is 0.11 for L45 and 0.98 for R01. The recorded partner, R35, is already down to 0.15. Each time refers to the centre of a bin in its own recording.

The same assignment also mispairs L19, L29 and L55. For these four records the wrong cycle costs 2.008 in spatial mismatch, less than the recorded pairing at 2.190. Comparing how each walker loads and unloads the plate reverses that preference. The mismatch in the load traces falls from 6.537 for the cycle to 0.604 for the recorded pairing.

## Two separate observations per foot

The [CAD WALK Healthy Controls data](https://zenodo.org/records/1265420) contain separate left and right trials. The study folder identifies the participant. We use the first and last trials (01 and 24) on each side for all 55 participants. The 220 original paths and hashes are in [source.json](source.json). The two sides have independent permutations. The labels come from joining the study codes.

Each PNG shows the measured pressure field over time. Average ten consecutive 500 Hz samples for each 20 ms frame, zero-pad after the recording and display the sensor grid at its physical aspect ratio. Normalize each trial by its own maximum before rounding to eight bits. In a 16-bit pilot, a solver recovered relative pressure scales from the quantization intervals. Averaging before display removes the regular spacing of the raw readings.

## Replaying the template baseline

[previous.py](previous.py) restores the earlier canvas and applies the PCA alignment, rotation search, `cv.matchTemplate` and one-to-one assignment from [40f72f7](https://github.com/SelfGala/vision-last-exam/blob/40f72f70159fe72de8ee13f916a61330c64d3b93/tasks/forensics-barefoot-pairs-001/solution/solver.py) to each trial's maximum-pressure image. Each cell gives correct pairs out of 55 at smoothing widths of 1, 1.5 and 2 pixels.

| Input | First trial | Last trial |
| --- | --- | --- |
| Binary contact | 40, 42, 37 | 45, 40, 40 |
| Pressure | 45, 45, 41 | 48, 45, 41 |

Pooling both trials gives the spatial method more evidence. Across the four trial combinations, their mean, their minimum cost and a median-normalized minimum, the best binary result is 48/55. The best pressure result is 52/55. Timing alone recovers 17/55.

## How the two signals combine

Mirror the right foot and align the long axes at physical scale. Keep the best of the four trial comparisons after normalizing each cost matrix by its median. For the time signal, sum the pressure across the plate at each instant, divide by the trial's peak load and average the two curves for each foot. Compare these curves by squared distance, retaining the timing of lift-off. Divide both final matrices by their respective medians and minimize spatial cost plus 0.35 times timing cost over complete assignments.

The [reference solver](../solution/solver.py) recovers 55/55. The same assignment wins at all nine combinations of three smoothing widths and timing weights 0.25, 0.35 and 0.50 with pressure retained. Forbidding each winning pair in turn and solving again gives a best alternative of 20.235482 versus 20.106131. That alternative exchanges the right feet of L12 and L32.

## The blind run

![Recorded pairs and load curves for the two right feet exchanged by the model](evidence.png)

In a fresh offline run GPT-6.3 Astra xhigh got 53/55. It exchanged the partners of L22 and L55. For those two rows its assignment costs 1.647209 and the recorded one costs 1.482095. The prompt-only and metadata-only controls got 0/55 and 5/55.

## Reproduction

Run from the task root with Python 3.11, NumPy, SciPy and OpenCV.

```sh
python authoring/check.py
python authoring/previous.py
python authoring/diagnostic.py
python authoring/evidence.py
python authoring/reconcile.py "SOURCE"
```

The first command checks hashes and replays the saved predictions through the verifier. The next three reproduce [the original template results](previous.json), the comparison across both walks and the two figures. The last command rebuilds the visual inputs and labels from the original `CAD_WALK_Healthy_Controls_Dataset.zip` (SOURCE). See [runs.json](runs.json) for the blind trials and [diagnostic.json](diagnostic.json) for the measured comparisons.
