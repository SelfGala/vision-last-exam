# Following a point on a desk globe

## The three takes

In A, follow the coastlines and the equator as the hand repeatedly covers the sphere. In B the stand moves across the table. By B090, the camera is looking at the globe from another direction. In C the upper part of the globe is in shadow. [Three tracks](tracks.jpg) compare the image reconstruction with the sensor reference. Run `python authoring/inspect_track.py tracks.jpg` to regenerate the figure.

## Reconstructing from the photographs

Run `python authoring/witness.py result.json` from the task root with NumPy, SciPy and OpenCV. It reads the released JPEGs and camera file. The [saved reconstruction](recovered.json) gets 58/58, with 4.36° maximum angular error and 1.66° RMS.

1. Fit the limb in each image, remove distortion and intersect viewing rays with a unit sphere. Project the visible texture into a longitude chart using the opening axle direction.
2. Correlate local map features at multiple time separations. Solve the graph of phase differences with a robust loss. Using the initial axle throughout is an approximation for the turning stand in B.
3. For C, combine the bright observations from A into one longitude map, match each dim chart to that map and find a continuous sequence of longitudes. Subtract the recovered opening longitude for C before rotating the point.

Run `python authoring/controls.py` for the [six adjacent-frame comparisons](diagnostic.json). Both median flow and the sphere-based phase estimate reach at most 24/58 at the 5° limit. Occlusion by the hand introduces drift. Registering each take separately gets 49/58. The shared map resolves the remaining nine in C.

### Where the map changes the answer

The separate reconstruction misses five consecutive queries from C024 to C048 and four from C072 to C090. Compare the middle row of the [track plot](tracks.jpg), where the stand moves, with the bottom row, where features are hard to see in shadow.

| Query | Error with separate maps | Error with the shared map |
|---|---:|---:|
| C024 | 40.62° | 0.42° |
| C042 | 42.57° | 1.26° |
| C078 | 64.84° | 2.10° |
| C084 | 64.78° | 2.20° |

Run `python authoring/witness.py separate.json --separate` for the first column and compare with [recovered.json](recovered.json) for the second. For each direction, take the angle to the corresponding unit vector in [the sensor reference](../tests/gt.json). The largest remaining image error occurs in B054 at 4.36°. The two reported trajectories use the same rim fitting, camera calibration and query times.

## Sensor reference and alignment

[RBO](https://doi.org/10.5281/zenodo.1036660) takes `globe01_o`, `globe02_o` and `globe05_o` supply 283, 255 and 193 original RGB frames. Remove three at each end, take every second frame and crop to rows 48 through 419. Every sixth delivered image after the opening image is scored. This yields 58 queries.

Use the RGB header timestamps in `camera_rgb_camera_info.csv`. Each matches its RGB filename within 0.501 ms. Interpolate the motion-capture orientations by spherical linear interpolation, and the unwrapped joint angle by linear interpolation. Write B(t) for the orientation of the stand in optical camera coordinates, q for the signed joint angle and a for the URDF axle in stand coordinates. The marked direction is

`B(t) Rot(a, q(t) − q(0)) B(0)ᵀ [0, 0, 1]ᵀ`.

The [source excerpts](../solution/records.json) supply these poses for the reference computation. Measuring direction from the moving centre cancels stand translation.

## Angular tolerance

The [timing check](timing.json) compares two reconstructions from the same motion-capture system. The estimate from the stand pose and joint angle differs from the tracked sphere marker by at most 4.79° (2.22° RMS). Shifting timestamps by ±16.7 ms changes any direction by at most 2.21°. The 5° per-frame limit covers the measured discrepancy, and the 4° RMS limit constrains drift.

Put `globe.tar.gz` and the three take archives from the [source index](source.json) in one directory. Run `python authoring/replay.py ARCHIVE_DIR` to verify archive hashes, frames, poses, the timing comparison and all 58 directions.

## Blind evaluation

[GPT-6.3 Astra High](visual.json) scored **58/58** (`reward = 1`) on the 5° prompt in one fresh run with local tools, offline by instruction (`web_search = 0`). It tracked map features and estimated the stand rotation in B. The largest error was 2.46° at C084. RMS error was 1.07°.

Rescoring the [High](earlier_high.json) and [xhigh](earlier_xhigh.json) answers from the 8° prompt at 5° gives 58/58 for both. The images, query times and reference directions are identical. The earlier [prompt-only answer](text.json) and [metadata-only control](sidecar.json) each get 12/58 (`reward = 0`).

Run `python authoring/regrade.py` from the task root to check [input hashes](manifest.json) and score each [saved answer](runs.json), including the image-only reconstruction.
