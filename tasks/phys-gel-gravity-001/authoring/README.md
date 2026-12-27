# Auditing the falling-laboratory task

## What was measured

Ten different experimental recordings from the [VIP-DROP2 archive](https://doi.org/10.5281/zenodo.15806543) show five formulations of Carbopol spreading on a wet film. Each formulation occurs once at ground gravity and once during free fall in the ZARM drop tower. The nominal dispense setting is L0, Q1. See [Heitmeiter et al., Spreading droplets of yield-stress fluids with and without gravity](https://arxiv.org/abs/2507.04379) for the apparatus and the role of gravity, surface tension and yield stress.

The free-fall label refers to the experiment inside the falling capsule. The camera moves with the apparatus. No part of the scene is synthetic.

## Source of the key

The archive's per-run JSON file has a `g` field. Zero maps to `flight` and one to `ground`. The same information appears in the original recording names. The cropped pictures contain neither those names nor the JSON data. The two conditions for each recipe use the same apparatus configuration. All five pairs are present.

The table in `source.json` lists every original filename, source checksum, exact Matroska cluster byte offset, original pixel hash, rotation direction and the source metadata. A frame was decoded from the first complete cluster at or after the midpoint of each file by byte count. This identifies a picture independently of playback rate. It does not assume that byte fraction is time fraction. Each picture was rotated to put the plate below the drop. The needle and substrate set the crop centre and height. Crops were resized isotropically and a single gain per image normalized a clear patch of background. The key never enters this transform.

With the archive metadata and original videos available, `python authoring/rebuild.py SOURCE_DIR P01` checks an original file against the archive checksum, re-decodes the specified frame, and checks both the result and its label. Omit the ID to check all ten. Rebuilding requires FFmpeg, NumPy and OpenCV. It is separate from grading.

## Why there is useful signal

On the ground the hydrostatic pressure gradient favours spreading across the plate. A yield-stress gel can still retain a dome. Comparing absolute height across different camera views or gel formulations can therefore be misleading. In this selection the effect becomes separable by comparing the ratio of height to lateral span within similar apparatus views.

1. Inspect the apparent needle diameter above the drop. Four narrow-needle views form a group. Among the remaining six, two have a strong horizontal reflection at the substrate. This leaves three optical configurations of size 4, 4 and 2. They are recognizable without a gravity label.
2. Estimate the unobstructed intensity in each column from the background at the top. Exclude the needle and the horizontal substrate reflection. Measure height above a common lower cut and horizontal span of the remaining silhouette. The lower cut is shared within an optical setup.
3. Every formulation has a ground and flight exposure in the same setup. Assign the higher half of the height-to-span ratios in each group to free fall. This ordering is an empirical observation for these ten runs. A general gravity meter would require additional information about the fluid.

The input-only program reads just the released PNGs. At each of four intensity differences (21, 24, 27 and 30 on the 8-bit scale) the smallest flight ratio exceeds the largest ground ratio in each group. The smallest separation is above 0.016. Even after exploiting the three equal-count groups, there are 6 × 6 × 2 = 72 balanced labelings. Without grouping there are 252.

## Checks and blind trial

Run `python authoring/check.py` to check the hashes of the frozen inputs, source pairing, all four single-threshold solutions and the saved blind answer. Run `python solution/solver.py environment/assets` for the combined decision and `python authoring/test_predictions.py` for verifier tests.

A fresh GPT-6.3 Astra xhigh agent received only the public instruction and ten PNGs with local analysis tools. It reported zero web searches and zero network calls. Windows did not provide separate network-namespace isolation. The agent grouped frames by needle and substrate appearance and inspected edge slopes, heights and apparent nozzle penetration. Its valid five-five assignment had six correct labels. The errors are in the two groups containing more than one formulation. The recorded answer is in `blind.json`. This is one blind trial, with no claim about a model-wide success rate.
