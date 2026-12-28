# A quarter turn later, is that still the same cutting edge?

## Where the decision changes

F14 shows the ambiguity. Its starting angle is 290.53°. Cubic interpolation of the center and width traces favors 200.30°, almost one flute away. Keeping the weak side harmonics resolves F14 and all other groups. Unweighted harmonic fitting gives 120/128. Two neighboring pairs of masks for cutter B are duplicates. Dropping all four affected views leaves 128/128.

Measure the midpoint and width of the silhouette down the helix. Fit a regularized angular model on the supplied calibration masks, retaining weak harmonics that differ from flute to flute. Search all starting slots against all five views of each group. The closest out-of-tolerance competitor costs 1.100 times the best fit, and all 128 predictions are within 0.91° against a 3° gate.

## Source and labels

The ELTE-TCM-46k release records an angle in each file name. Its nominal one-revolution register gives all 128 first-view labels. Each cutter has its own origin.

Use the eight 8 mm four-flute cutters 079–082 and 084–087. Crop the source’s tilt-corrected masks in common coordinates. Remove the repeated 360° endpoint to obtain 399 slots per cutter. Reserve every 16th slot for calibration. Each of 16 disjoint groups per cutter contains five views at a step of 25 slots. The selection seed is in source.json.

[Hugging Face](https://huggingface.co/datasets/alirezafalah/ELTE-TCM-46k) · `alirezafalah/ELTE-TCM-46k@1a1879edc5e6412e5654b1383214497a94757a64` · CC-BY-4.0. See `../NOTICE` for credits and `source.json` for the source records.

## Measurement checks

The source angles are nominal register values rounded to 0.01°. The scoring window is 3°, a little over three slots.

The index lists every input mask and its recorded angle. See `controls.json`, `indices.json`.

## Independent evaluation

GPT-6.3 Astra xhigh received the prompt and assets in a fresh context with offline instructions (`web_search = 0`). 128/128. The model estimated axial displacement and aligned the helical profiles, including a check on an unstable band of cutter H. Thumbnail correlation with cubic interpolation gets 100/128.

A separate context received only the ten task prompts. This answer scored 0.

`runs.json` records the evaluations. `visual.json` and `text.json` are the answers scored by the verifier.

## Reproduce

From the task root use Python 3.11 with NumPy, SciPy and OpenCV.

```sh
python authoring/check.py
python authoring/diagnostic.py
python authoring/reconcile.py "PATH_TO_SOURCE"
```

The first command checks the frozen inputs and verifier, including both saved predictions. The second reproduces the comparison in `diagnostic.json`. For the last command, set `PATH_TO_SOURCE` to the original masks_tilted.tar.gz archive. The source check reads the public records independently of the visual solver.

To run the solver, copy `environment/assets` to an empty work directory, set `VLE_WORKSPACE_DIR` to that copy and run `python solution/compute.py`. The solver writes `answer.json` there. The verifier compares it with `tests/gt.json`. 1 if each of 128 angles in [0,360) has circular error at most 3 degrees. Otherwise 0.
