# Two reflections can agree and still be wrong

On [pane B](../environment/assets/pane_B/meter.json), both shots favor B at Q245. Averaging the four analyzer angles gives A minus B of −35.76 and −78.13 levels. The separate reference measures **+41.89**. At Q251 the shots also favor B by 39.30 and 47.91 levels, but the reference differs by just 0.78. The joint fit recovers A at Q245 and a tie at Q251.

## What changed

The previous task gave individual reference readings near the test sites. Here each reading averages six spatially scattered spots, with each spot used once. The original 116 pairs are retained under new IDs and random left/right ordering. The earlier point estimator, assigning each calibration site its pool mean, gets at most **94/116** on those same pairs over 30 settings.

The two real captures show different reflections over the same display. The additional cases test when they agree. In 100 pairs the same side appears brighter by 24–85 levels in both shots. The reference gives 39 ties and two reversals. In 94 pairs the apparent differences are both below 13 levels, yet 30 have more than 36 levels of contrast in the reference.

## From the glass to the display

At each spot, measure the four analyzer levels in each capture. Use their means, differences between perpendicular analyzers and the darker of the two shots at each angle. Allow the response of these channels to vary smoothly across the pane. For each calibration pool, average the six location-specific feature rows before fitting their one measured value.

The reference uses a 7 by 4 cosine basis and ridge regularization. The smaller 5 by 3 basis gives 151 coefficients including the intercept, with full column rank on all eight panes and the same 310 answers. A threshold of 21 levels lies midway between the two specified contrast regimes. The reference fit's closest decision, Q186, is 4.29 levels from this threshold.

| Estimate | Correct out of 310 |
| --- | ---: |
| Coordinates and pooled levels only | 152 |
| Best single analyzer image | 248 |
| Point estimates over 30 angle and bandwidth settings | 237 |
| Two captures with analyzer angles averaged away | 278 |
| Spatially uniform response, keeping polarization | 303 |
| Joint spatial response and pool averages | 310 |

[diagnostic.json](diagnostic.json) gives all settings and the results of allowing each baseline its best integer threshold from 5 through 60. All nine combinations of 6–8 horizontal terms and three ridge values pass with the full model. Fitting the eight angle channels directly in the same spatial model also passes, with a smaller decision margin.

## Reference and sampling

Use the upper 432 rows of the two four-angle input sets in each of the eight [PolaRGB](https://huggingface.co/datasets/Mingde/PolaRGB) test scenes. The reference is the separate `gt/NN/0000_rgb.png` image converted to grayscale by OpenCV. Its 11 by 11 means set the labels. The pooled values are computed from that photograph. The authors describe the capture in [PolarFree](https://openaccess.thecvf.com/content/CVPR2025/papers/Yao_PolarFree_Polarization-based_Reflection-Free_Imaging_CVPR_2025_paper.pdf). See [NOTICE](../NOTICE) for the CC BY-NC 4.0 license.

The calibration centers start at (11, 11) on a 24-pixel grid. A fixed permutation groups 918 centers into 153 pools. Query centers lie halfway between calibration rows and columns. No calibration square overlaps a query square. The additional pairs use distinct locations over 180 pixels apart and the two observed contrast bands above. The test samples include both reference regimes wherever available. Every label survives all 81 combinations of independently shifting each center by −3, 0 or +3 pixels along each axis. [source.json](source.json) gives source hashes and per-pair measurements.

## Independent evaluation

GPT-6.3 Astra xhigh solved the earlier version and scored **310/310** in a fresh run on this revision (`web_search = 0`, offline by instruction). It used Gaussian process regression over polarization, position and saturation, with each observation constraining six locations. It flagged Q245 and Q208 among the difficult cases. A separate prompt-only run got 102 correct. That run and the metadata control both scored 0. See [runs.json](runs.json) and [iterations.json](iterations.json).

## Reproduction

From the task root with Python 3.11, NumPy, SciPy and OpenCV, run

```sh
python authoring/check.py
python authoring/diagnostic.py
python authoring/reconcile.py PATH_TO_POLARGB_TEST
```

The first two commands check the packaged files, verifier, saved answers and comparisons. The last command needs the `test` directory containing `input` and `gt`. It checks every image, calibration average and label directly against the release.
