# Where does a bend put the ink outside the stereo overlap?

## One crossing to inspect

In Q17, row 6 column 3 projects to (135.62, 194.72) in A. Its projection in B is (296.47, 189.61), beyond the rightmost column 279. Both views show part of the upper and lower borders. Only A shows the left edge. B is shown in its recorded orientation.

| Q17 A | Q17 B |
| --- | --- |
| ![Q17 partial view A](../environment/assets/Q17_A.png) | ![Q17 partial view B](../environment/assets/Q17_B.png) |

A single-stage surface fit puts this crossing 9.99 mm from the measurement. First fitting the broad bend, then relaxing the bending penalty brings the error to 1.70 mm. The other 19 poses use the same procedure.

## How the two partial views constrain the sheet

Each camera sees two printed corners. Recover the printed rim and tick centroids, then measure the print-to-ink offset from the calibration pose. Fit the four corners together to initialize a grid. In the overlap, the two projections constrain depth. To carry that shape into the single-view regions, preserve adjacent and diagonal distances on the paper while fitting the visible curves and ticks. The ticks constrain displacement along a border.

| Fit on the same 180 targets | Within 5 mm | Max mm | RMS mm |
| --- | ---: | ---: | ---: |
| Rigid plane fitted to the corners | 24 | 56.45 | 22.68 |
| One-stage surface fit | 176 | 9.99 | 1.40 |
| Two stages without ticks | 180 | 4.91 | 1.14 |
| Two stages with ticks | 180 | 2.51 | 0.81 |
| Alternate border and tick weights | 180 | 2.03 | 0.79 |

The 99 crossings inside just one image have 0.88 mm RMS error. The 81 in both have 0.72 mm RMS error. Visible rim intervals in the reference pose have a median projection of 16.48 px in A and 15.82 px in B for about 13.1 mm of material. The fit meets both original limits with either weighting. Removing ticks also passes, with less margin.

## Independent measurements

[DOT](https://doi.org/10.13021/ORC2020/XXLVXM), P01 in `P01-10.zip` v29.0. The 180 labels and verifier are byte-identical to the previous revision. Frame 1 supplies the reference pose. Queries use frames 91 through 1711 at stride 90 and frame 1799. Every image uses the same crop for its camera, defined in `source.json`. Shift the projection origin by (115,10) for camera 3 and (32,42) for camera 5. No resizing is applied.

The source XYZ files determine the answers. The withheld UV view offers a cross-check. Projecting these coordinates through camera 6 gives a median offset of 0.87 pixels to the local fluorescent ridges, with 95% within 1.90 pixels. Visibility uses the pixel footprint from −0.5 to width or height minus 0.5. One projection is within a pixel of the crop edge, 0.336 px outside B for Q04 row 6 column 3.

## Blind evaluation

GPT-6.3 Astra xhigh used local Python in a fresh context with web access disabled by instruction. It fit nearly isometric B-spline surfaces to borders, ticks and the outer paper edge, weighting finer fits more heavily for sharper bends. The final answer passes at 1.951 mm maximum and 0.553 mm RMS. RMS is 0.548 mm on single-view targets and 0.559 mm on overlapping ones.

`trial_prompt.md` preserves the wording used for both blind runs. After checking camera extrinsics I removed the reversed height descriptions “from above” and “from below” from the public prompt. `check.py` verifies that exact edit and all 43 input files.

Prompt-only and calibration-only controls fail. The latter repeats the measured reference grid and reaches 50.77 mm RMS. `runs.json` also records the original pass and a full-view development trial with a virtual inspection head.

## Reproduce from the task directory

```bash
python authoring/check.py
python authoring/diagnostic.py
python authoring/reconcile.py /path/to/P01
```

The first two commands use the packaged files. The last checks the original files, both crops and their matrices, all target coordinates and the UV projections.
