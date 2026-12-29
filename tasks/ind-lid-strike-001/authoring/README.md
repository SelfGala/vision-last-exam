# Where the lid stops

## Two strips, one hinge

Compare G20 with G30 in [rig.json](../environment/assets/rig.json). Both strips rotate about the same axis, at azimuth 90°. At offset +11 mm the strip hits at 54.425° and 10.25 mm. At −11 mm it clears that body and reaches 42.808° and 36.75 mm. [Projection overlay](projection.png) shows which rims constrain those surfaces.

## From photographs to contact

The [rim measurements](../solution/rims.json) locate the end centres on the photographs. Match the raised ends across the two views. Recover the axes of the five lying cylinders at a height of 9 mm and the elevated bodies by reprojection. The vertical can has a single visible top. The [photograph-based oracle](../solution/compute.py) detects and refines tag corners, fits the two camera poses and samples the eight bodies using their nominal dimensions.

With the outward unit vector n and its perpendicular t, retain a point p if its lateral coordinate differs from the strip offset by at most 4 mm. Set d = 51 − n·p in the tabletop plane. The maximum of atan2(z, d) gives the first contact on descent. Report that angle and the corresponding d.

## Independent measurement

[TIP3D V2](https://zenodo.org/records/22771386) provides the two photographs and the separate laser surface of the stack in `Tray1/G-MS-I-LO-1/stacked`. [Source records](source.json) list the original filenames, hashes and per-mount stability measurements. The laser is levelled against the table and sampled on a 0.5 mm grid. A 3 × 3 median suppresses isolated returns.

The candidate grid covers 12 azimuths at 30° intervals and offsets −22, −11, 0, 11 and 22 mm. For each candidate, vary the median window between 3 × 3 and 5 × 5 and the strip half-width between 3, 4 and 5 mm. Keep a mount if its contact shifts by at most 1.5° and 2.5 mm and every rival more than 7 mm away trails by at least 1.8° across these settings. The scan alone retains 38 of 60.

The largest observed shifts are 1.3622° and 2.2991 mm. Fourteen angles shift by more than half a degree. The per-mount limits of 4° and 5 mm also allow for photographic rim placement. The RMS limits of 2° and 2.5 mm constrain systematic errors.

## Controls and replay

Run `python authoring/replay.py PATH_TO/ground_truth.ply` from the task root to reconstruct the contact list and check the laser labels. Run `python authoring/controls.py` to reproduce [the comparisons](diagnostic.json). The three silhouette hulls pass 11, 13 and 12 mounts. Even with the reconstructed bodies, ignoring the slots passes 18. Given the rim correspondences, all four edge radii from 0 to 1.2 mm pass. Those correspondences are the visual work that the geometric calculation depends on.

## Blind evaluation

One independent GPT-6.3 Astra xhigh trial received the [prompt](../instruction.md) and released assets in a fresh context. Local computation and image inspection were available. Network use was excluded by instruction, with zero web searches.

**38/38 contacts, maximum errors 2.55° and 3.24 mm, RMS 1.12° and 1.26 mm, reward 1.** Calibrated both views with fiducials, reconstructed eight bodies, simulated 3x3 filtered contacts and checked camera and rim perturbations.

A separate prompt-only run scored 0. The [non-image control](sidecar.py) scored 0 (3/38 scored groups). [Run records](runs.json) include the answer hashes and component scores. [Input hashes](manifest.json) identify the exact trial version. The [visual answer](visual.json), [prompt-only answer](text.json) and [non-image answer](sidecar.json) can be regraded with the submitted verifier.

From the task root run `python authoring/regrade.py`. This uses the task's verifier on copies of the saved answers in a temporary workspace.
