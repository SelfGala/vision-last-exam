# Where did the mark on the back of the globe go?

A hand covers the map, the base turns and the camera sometimes sees little more than ocean. Each take starts with an imaginary dot pointing directly away from the camera. The photographs are unordered. To find the dot again, identify which part of the map is facing the camera and how the globe is mounted.

![Three comparisons at A11, B02 and C03](tracks.jpg)

The crops are at native resolution. C is displayed at 3× gain. The first row replays the blind solver, the second compares a sensor counterfactual with the blind answer, and the third compares two image reconstructions.

## What changed after review

The [ordered version](https://github.com/SelfGala/vision-last-exam/tree/007f1fadb7618956cb05e3f41f61e04971e6939a/tasks/phys-globe-stamp-001/authoring) supplied 358 consecutive sampled views. High solved its 5° prompt. High and xhigh also passed when their answers from the 8° prompt were rescored at 5°.

This revision keeps the three starting photographs and **every one of the 58 scored photographs**. It removes the 297 intervening views and shuffles the queries within each take. [selection.json](selection.json) maps the new names to the original frame IDs. The 61 retained JPEGs and [verifier](../tests/evaluate.py) are byte-identical to the previous version. Each of the 58 sensor directions has a new key and the same value. The [input manifest](manifest.json) was fixed before the new trial.

## One blind run and a replay of its solver

[GPT-6.3 Astra High](visual.json) solved **58/58** on the shuffled photographs, with 2.33° maximum error at C03 and 0.99° RMS. This was one fresh context with local Python tools, offline by instruction (`web_search = 0`). See [runs.json](runs.json) for the answer hash, evaluation and input hashes.

High fitted the rims, used the sticker on the base to estimate stand yaw in B and inspected the unwrapped images. It estimated longitude from the positions of the continents in all 61 views. It then fitted relative longitudes from overlapping texture and used local optical flow to refine the 3D rotations.

[initialization.py](initialization.py) replays that particular solver from its [saved image measurements](readings.json). The centre is in globe radii, the yaw is in radians and `read_deg` is High's approximate reading of the map. The last three rows use the same rims, stand estimates, image correlations, search widths and flow refinement. Only the starting longitudes change.

| Post-run calculation | Within 5° | Largest error | RMS |
|---|---:|---:|---:|
| Map readings and stand pose before fitting | 22/58 | 25.83° | 8.37° |
| Start all longitudes at zero | 54/58 | 147.40° | 38.11° |
| Start each group at its own reference reading | 53/58 | 147.36° | 43.24° |
| Start each photograph at its own reading | 58/58 | 2.33° | 0.99° |

The four shared misses are A12, A11, A01 and A17, originally A072–A090. Compare the bottom edge of Australia in A11 with the arc of North America in A17. The nearby ocean texture is a poor guide to which side of the Pacific is in view. The zero start puts A11 147.40° away. Using the per-photo readings gives 0.97°. The [replay results](initialization.json) include the fit before flow refinement and the difference from the saved blind answer. These are calculations on one run.

## An independent route from the photographs

[witness.py](witness.py) uses the released JPEGs and `camera.json` alone. It estimates all angles without the blind solver's measurements or the capture order.

1. Fit the limb, undistort viewing rays and project surface texture onto longitude and latitude grids around the opening axle. Reduce the weight of the hand, glare and the foreshortened rim.
2. Estimate relative shifts for all pairs in a take. Fit a consistent set of angles on the circle from two starting estimates, a leading eigenvector and a maximum-weight spanning tree. Choose the lower robust residual on the image matches. The reference fixes the angular origin.
3. Accumulate the bright views of A into one map. Match each view of C to it, including C_start. Subtract the recovered phase of C_start, then rotate the opening vector. A full turn gives the same direction.

| Comparison on the same 58 queries | A | B | C | Total |
|---|---:|---:|---:|---:|
| Best direct SIFT match to the reference | 12/23 | 16/20 | 5/15 | 33/58 |
| Best SIFT spanning tree | 11/23 | 20/20 | 12/15 | 43/58 |
| Match each unwrapped view to its own reference | 13/23 | 19/20 | 6/15 | 38/58 |
| Jointly register each take separately | 23/23 | 20/20 | 5/15 | 48/58 |
| Register C against the map built from A | 23/23 | 20/20 | 15/15 | **58/58** |

The [SIFT comparison](cvcompare.py) uses contrast enhancement and the same fitted rims. It lifts keypoints to the sphere, fits rigid rotations by consensus and either matches directly or composes them along a tree. Ratio cutoffs of 0.65, 0.75 and 0.85 give six settings. The best tree connects every photograph.

**C03, formerly C084.** The shadowed view shows part of western Africa and the Atlantic. The separate fit misses by 68.56°. Its error falls to 2.36° using A. The strongest correlation with the bright map is 0.153, compared with 0.065 for the best shift more than 9° away. Across all 16 C views the strongest peak is at least twice that rival. The [diagnostic](diagnostic.json) lists the shift, peak and rival for each image along with per-query errors.

The [saved reconstruction](recovered.json) has 4.24° maximum error at B11 and 1.63° RMS. It approximates B by an effective rotation around the opening axle. Grids of 0.625°, 0.75° and 0.9° all give 58/58 with the two starts. With only the eigenvector start the 0.9° grid gives 45/58. This sensitivity motivated the second start. Both fits use the same image objective.

## Sensor reference and angular tolerance

The [RBO recordings](https://doi.org/10.5281/zenodo.1036660) `globe01_o`, `globe02_o` and `globe05_o` have 283, 255 and 193 RGB frames. For each, remove three frames at each end and keep every twelfth remaining frame starting with the first. Crop to rows 48 through 419 and encode at JPEG quality 90. The first view is the reference. Shuffle the remaining views in A, B, C order with one Python `Random(51520261229)` instance.

RGB header timestamps agree with the corresponding image filenames to 0.501 ms. Interpolate stand and camera orientations by spherical linear interpolation and the unwrapped joint angle linearly. Write `B(t)` for the stand orientation in camera coordinates, `q(t)` for the signed joint angle and `a` for the URDF axle in stand coordinates. The [recorded poses](../solution/records.json) give the direction

`B(t) Rot(a, q(t) − q(0)) B(0)ᵀ [0, 0, 1]ᵀ`.

Translation cancels because the origin follows the globe centre. **B02, formerly B060**, has 6.95° of joint motion and 8.92° of stand rotation. Holding the stand at its opening orientation while using the measured joint angles misses B02 by 8.21°, B06 by 5.56° and B11 by 6.81°. In B01 the stand has moved much farther across the image, yet its rotation contributes just 0.76° of direction error.

The [timing check](timing.json) compares this reconstruction with the sphere marker from the same motion-capture system. The largest difference is 4.79° at A15 and the RMS is 2.22°. Shifting all timestamps by ±16.7 ms changes a direction by at most 2.21°. The 5° limit covers the observed discrepancy. The 4° RMS limit constrains error across the take set.

## Checks without photographs

The [prompt-only](text.json) and [camera-only](sidecar.json) checks both hold the initial direction fixed and get 12/58, reward 0. The [camera file](../environment/assets/camera.json) supplies intrinsics, distortion and two opening axes per take. It has no per-query rotation or time.

Any single direction reused for a whole take can cover only targets within 10° of each other. Counting the 10° neighbours of every target, including itself, bounds such a rule by 5 successes in A, 10 in B and 4 in C. [regrade.py](regrade.py) verifies these [bounds](nonvisual.json) from the sensor directions.

## Reproduction

Run from the task root with Python, NumPy, SciPy and OpenCV. The first command regrades all four saved answers. The remaining commands write new comparisons outside the evidence files.

```sh
python authoring/regrade.py
python authoring/witness.py result.json
python authoring/controls.py comparisons.json
python authoring/initialization.py replay.json
python authoring/inspect_track.py figure.jpg
python authoring/sidecar.py prompt.json
python authoring/sidecar.py metadata.json --camera environment/assets/camera.json
```

For a source audit, put `globe.tar.gz` and the three take archives listed in [source.json](source.json) in one directory. Run `python authoring/replay.py ARCHIVE_DIR` to check archive hashes, the sampling and shuffle, image contents, calibration, timing and all 58 sensor directions.
