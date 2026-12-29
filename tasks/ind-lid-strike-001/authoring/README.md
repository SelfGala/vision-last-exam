# Where the lid stops

## Two strips, one hinge

Compare G20 with G30 in [rig.json](../environment/assets/rig.json). Both strips rotate about the same axis, at azimuth 90°. At offset +11 mm the strip hits at 54.425° and 10.25 mm. At −11 mm it clears that body and reaches 42.808° and 36.75 mm. [Projection overlay](projection.png) shows which rims constrain those surfaces.

## From photographs to contact

The [rim measurements](../solution/rims.json) locate the end centres on the photographs. Match the raised ends across the two views. Recover the axes of the five lying cylinders at a height of 9 mm and the elevated bodies by reprojection. The vertical can has a single visible top. The [photograph-based oracle](../solution/compute.py) detects and refines tag corners, fits the two camera poses and samples the eight bodies using their nominal dimensions.

With the outward unit vector n and its perpendicular t, retain a point p if its lateral coordinate differs from the strip offset by at most 4 mm. Set d = 51 − n·p in the tabletop plane. The maximum of atan2(z, d) gives the first contact on descent. Report that angle and the corresponding d.

## Independent measurement

[TIP3D V2](https://zenodo.org/records/22771386) provides the two photographs and the separate laser surface of the stack in `Tray1/G-MS-I-LO-1/stacked`. [Source records](source.json) list the original filenames, hashes and per-mount stability measurements. The laser is levelled against the table and sampled on a 0.5 mm grid. A 3 × 3 median suppresses isolated returns.

The candidate grid covers 12 azimuths at 30° intervals and offsets −22, −11, 0, 11 and 22 mm. For each candidate, vary the median window between 3 × 3 and 5 × 5 and the strip half-width between 3, 4 and 5 mm. Keep a mount if its contact shifts by at most 1.5° and 2.5 mm and every rival more than 7 mm away trails by at least 1.8° across these settings. The scan alone retains 38 of 60.

Across the 38 retained mounts, changing the filter and strip width shifts contact by at most 1.3622° and 2.2991 mm.

## Contact error against the laser scan

[The second reconstruction](edge_fit.py) starts from the same rim annotations. It fits each cylinder outline to intensity gradients in both views and casts vertical rays through the centres of a 0.5 mm grid. Both fits use the photographs. The second applies a 3 × 3 median filter to the reconstructed surface before computing contact.

| Reconstruction | Within 2° and 5 mm | Within 4° and 5 mm | Max angle | RMS angle | Max distance | RMS distance |
|---|---:|---:|---:|---:|---:|---:|
| Marked rims | 36/38 | 38/38 | 2.71° | 1.08° | 3.39 mm | 1.20 mm |
| [Refitted outlines](fitted.json) | 34/38 | 38/38 | 3.03° | 1.27° | 3.78 mm | 1.57 mm |

At G01 the refit predicts 53.65° at (26.25, 6.75) mm. The raw 3 × 3 laser grid centred there contains no returns. The filtered scan gives 50.99° at (23.75, 5.25) mm. The verifier allows 4° and 5 mm per mount and limits RMS error across all mounts to 2° and 2.5 mm.

### The two largest model errors

Both visual runs have their largest angular error at G01 and their largest distance error at G03. The two quantities test different parts of the contact geometry.

| Mount | Quantity | Scan | High | xhigh |
|---|---|---:|---:|---:|
| G01 | Opening angle | 50.99° | 53.31° | 53.54° |
| G03 | Horizontal distance | 35.17 mm | 31.88 mm | 31.93 mm |

Use the [mount definitions](../environment/assets/rig.json), [laser labels](../tests/gt.json) and [trial records](runs.json) to compare the other 36 contacts.

## Controls and replay

From the task root, run these checks with NumPy, SciPy and OpenCV.

- `python authoring/edge_fit.py fitted.json` reconstructs the grid and reports the predicted G01 location.
- `python authoring/replay.py PATH_TO/ground_truth.ply` rebuilds all 38 labels and checks local laser coverage at that location.
- `python authoring/controls.py` reproduces [the comparisons](diagnostic.json). The three two-view silhouette hulls pass 11, 13 and 12 mounts. A solid plate over the reconstructed bodies passes 18/38. With explicit rim correspondences, all four tested edge radii pass.
- `python authoring/regrade.py` checks the [input hashes](manifest.json) and scores the [saved answers](runs.json).

## Blind evaluation

GPT-6.3 Astra High and xhigh each ran once in a fresh context with local Python and image inspection, offline by instruction (`web_search = 0`).

| Attempt | Contacts | Max angle | RMS angle | Max distance | RMS distance | Reward |
|---|---:|---:|---:|---:|---:|---:|
| [High](high.json) | 38/38 | 2.32° | 0.98° | 3.29 mm | 1.24 mm | 1 |
| [xhigh](visual.json) | 38/38 | 2.55° | 1.12° | 3.24 mm | 1.26 mm | 1 |

Both runs reconstructed eight cylinders and simulated first contact. [Prompt-only](text.json) and [metadata-only](sidecar.json) controls passed 2/38 and 3/38 respectively, both with reward 0.
