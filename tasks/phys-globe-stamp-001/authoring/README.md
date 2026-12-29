# Following a point on a desk globe

## One point and three views of the same printed world

In A, follow the coastlines and the equator as the hand repeatedly covers the sphere. In B the stand moves across the table. By B090, the camera is looking at the globe from another direction. In C the upper part of the globe is in shadow. [Three tracks](tracks.jpg) compare the image reconstruction with the sensor reference. Run `python authoring/inspect_track.py tracks.jpg` to regenerate the figure.

## Reconstructing from the photographs

Run `python authoring/witness.py result.json` from the task root with NumPy, SciPy and OpenCV. It reads the released JPEGs and camera file. The [saved reconstruction](recovered.json) gets 58/58, with 4.36° maximum angular error and 1.66° RMS.

1. Fit the limb in each image, remove distortion and intersect viewing rays with a unit sphere. Project the visible texture into a longitude chart using the opening axle direction.
2. Correlate local map features at multiple time separations. Solve the graph of phase differences with a robust loss. Using the initial axle throughout is an approximation for the turning stand in B.
3. In C, separate registration within the take loses nine directions. Add `--separate` after the output path to run that ablation. Combine the bright observations from A into one longitude map, match each dim chart to that map and find a continuous sequence of longitudes. Subtract the recovered opening longitude for C before rotating the point.

Run `python authoring/controls.py` for the [six adjacent-frame comparisons](diagnostic.json). Both median flow and the sphere-based phase estimate reach at most 24/58 at the 5° limit. Occlusion by the hand introduces drift. Separate within-take registration reaches 49/58. Adding the shared map resolves the nine remaining directions in C.

## Sensor reference and alignment

[RBO](https://doi.org/10.5281/zenodo.1036660) takes `globe01_o`, `globe02_o` and `globe05_o` supply 283, 255 and 193 original RGB frames. Remove three at each end, take every second frame and crop to rows 48 through 419. Every sixth delivered image after the opening image is scored. All 58 directions use the same rule.

Use the RGB header timestamps in `camera_rgb_camera_info.csv`. Each matches its RGB filename within 0.501 ms. Interpolate the motion-capture orientations by spherical linear interpolation, and the unwrapped joint angle by linear interpolation. Write B(t) for the orientation of the stand in optical camera coordinates, q for the signed joint angle and a for the URDF axle in stand coordinates. The marked direction is

`B(t) Rot(a, q(t) − q(0)) B(0)ᵀ [0, 0, 1]ᵀ`.

The [source excerpts](../solution/records.json) supply these poses for the reference computation. The point is fixed to the sphere and the direction is relative to the moving centre. No translation is added.

## Why 5° per direction?

The [timing check](timing.json) compares the stand-and-joint reconstruction with the tracked ball marker. The two reconstructions share a motion-capture system. Across all 58 directions they differ by at most 4.79° with 2.22° RMS. Shifting all timestamps by ±16.7 ms changes any one direction by at most 2.21°. The 5° cap accommodates the observed reconstruction discrepancy and the 4.36° maximum error of the image-only solution. The 4° RMS limit also constrains sustained drift.

Put `globe.tar.gz` and the three take archives from the [source index](source.json) in one directory. Run `python authoring/replay.py ARCHIVE_DIR` to verify archive hashes, frames, poses, the timing comparison and all 58 directions.

## Blind evaluation

One fresh **GPT-6.3 Astra High** trial received the 5° prompt and the released inputs. It used local Python and image inspection, with network use prohibited by instruction and zero web searches. The solver matched surface features and estimated rotation of the stand in B. [Its answer](visual.json) passed 58/58 with 2.46° maximum error, 1.07° RMS and reward 1. The largest deviation was C084 in the dim sequence.

The [earlier High](earlier_high.json) and [earlier xhigh](earlier_xhigh.json) answers came from the 8° prompt. Both still pass 58/58 when rescored at 5°. The earlier prompt-only answer and the metadata-only control each pass 12/58 under the current rule, reward 0. All images, query times and reference directions stayed fixed.

Run `python authoring/regrade.py` from the task root to check [input hashes](manifest.json) and score each [saved answer](runs.json), including the image-only reconstruction.
