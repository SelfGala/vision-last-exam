# Recovering the spindle register from a moving inspection window

![Three windows at their original camera heights](evidence.png)

Q093 and Q205 occupy successive angular slots but share no camera rows. Q105, one slot farther on, overlaps Q093 by 132 raw rows and Q205 by 316. The two disjoint views have a directed score of 0.111. Their respective links to Q105 score 0.739 and 0.809. There are 40 adjacent pairs with disjoint row ranges around the revolution.

## Reconstruction

An axial change of crop position also shifts the image sideways because the spindle is tilted. Correct that shear using the measured angle. Long highlights follow the helix. Small wear marks produce gradients in two directions and can be tracked across overlapping windows. Weight the high-frequency detail by the local gradient structure and search vertical overlaps for a series of leftward shifts.

The strongest shifts estimate signed angular increments. Fit all increments on the unit circle with seven calibrated phases fixed. Assign each register slot once in circular order and allow adjacent exchanges where they reduce the discrepancy with the motion measurements. The [reference implementation](../solution/compute.py) uses 1,454 directed links at a correlation cutoff of 0.40.

| Test | Result |
| --- | ---: |
| Width and midpoint Fourier fit with one-to-one assignment, best of five thresholds | 5/392 |
| Local next-view choice, including anchors | 301/399 links |
| One-to-one next-view assignment, including anchors | 291/399 links in 17 cycles |
| Global fit without correcting the shaft tilt | 354/392 |
| Global fit with tilt correction | 392/392 |

Choosing a successor by a one- or two-pixel shift breaks the revolution into 17 cycles even with a one-to-one assignment. The largest contains 187 views. The global comparisons use 1.35 output pixels of lateral motion per slot. This is an approximate texture speed on the visible relief. The reference gives 388 exact slots and four errors of one slot. The source samples 360°/399 per position and rounds each label to 0.01°, so adjacent recorded angles can differ by 0.90° or 0.91°. The tolerance admits one slot. At cutoffs 0.39 and 0.40 all three tested motion scales pass. Weaker edges at 0.36 or 0.38 admit wrong links, giving 388–390 correct.

## What fixes the angle

The [ELTE-TCM-46k release](https://huggingface.co/datasets/alirezafalah/ELTE-TCM-46k) records a nominal angle in each TIFF filename. The first cutter from the earlier set, tool079, supplies one full revolution. The other seven cutters are outside this revision. All 399 distinct positions are present. The repeated 360° endpoint is omitted. Every 57th position is a reference. The remaining 392 positions form the test set.

Each image is a 576 × 448 colour crop of a 2600 × 2128 photograph, reduced fourfold. The crop heights were drawn independently of the angles and kept from the fixed-column pilot. Crop centres follow the 1.14496° shaft tilt from `applied_per_tool_rotations.json`. [source.json](source.json) gives the exact windows, archived paths and hashes. See the [authors' description of the imaging setup](https://doi.org/10.21203/rs.3.rs-11941554/v1).

## Isolated rerun

The [new prediction](isolated.json) matches all 392 recorded angles exactly. Maximum and RMS circular error are both 0.00° (`reward = 1`). The seven calibration views are excluded. The model used overlapping crops to estimate the displacement of surface marks over a full turn, corrected for the spindle tilt and checked the resulting order with local patch matches.

The rerun used a fresh GPT-6.3 Astra xhigh session in Codex CLI with Python enabled. The agent received `instruction.md` and the released assets. Windows MXC blocked outbound traffic from the shell and its child processes (`sandbox_workspace_write.network_access=false`). Web search was disabled and `approval_policy="never"` prevented escalation.

Before opening the inputs, the first Python command checked `CODEX_SANDBOX_NETWORK_DISABLED=1` and attempted a TCP connection to `1.1.1.1:443`. Windows denied it with `WSAEACCES` (10013). [runs.json](runs.json) records the launch flags, probe output, input manifest and answer hash.

Run `python authoring/check.py --per-view` for one CSV row per query with the predicted angle, recorded angle, circular error and pass flag.

The [original run](visual.json) also recovered 392/392 exactly. Some of its analysis commands ran outside the sandbox to write local files. The fixed-column pilot passed separately. Prompt-only and metadata-only controls reached 3/392 and 2/392.

## Reproduction

Run from the task root with Python 3.11, NumPy, SciPy and OpenCV.

```sh
python authoring/check.py
python authoring/diagnostic.py
python authoring/evidence.py
python authoring/reconcile.py "SOURCE"
```

The first command checks hashes and replays the saved predictions through the verifier. The next two reproduce the controls and figure. The last command rebuilds the visual inputs and labels from the original `images/tool079.zip` file (SOURCE). See [runs.json](runs.json) for the blind trials and [diagnostic.json](diagnostic.json) for the measured comparisons.
