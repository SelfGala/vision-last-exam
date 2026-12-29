# Following a point on a desk globe

## One point and three views of the same printed world

In A, follow the coastlines and the equator as the hand repeatedly covers the sphere. In B the stand moves across the table. By B090, the camera is looking at the globe from another direction. In C the upper part of the globe is in shadow. [Three tracks](tracks.jpg) compare the image reconstruction with the sensor reference. Run `python authoring/inspect_track.py tracks.jpg` to regenerate the figure.

## Reconstructing from the photographs

Run `python authoring/witness.py result.json` from the task root with NumPy, SciPy and OpenCV. It reads the released JPEGs and camera file. The [saved reconstruction](recovered.json) gets 58/58, with 4.36° maximum angular error and 1.66° RMS.

1. Fit the limb in each image, remove distortion and intersect viewing rays with a unit sphere. Project the visible texture into a longitude chart using the opening axle direction.
2. Correlate local map features at multiple time separations. Solve the graph of phase differences with a robust loss. Using the initial axle throughout is an approximation for the turning stand in B.
3. In C, separate registration within the take loses nine directions. Add `--separate` after the output path to run that ablation. Combine the bright observations from A into one longitude map, match each dim chart to that map and find a continuous sequence of longitudes. Subtract the recovered opening longitude for C before rotating the point.

Run `python authoring/controls.py` for the [six adjacent-frame comparisons](diagnostic.json). Median image flow with the estimated centre motion removed reaches 32/58 at best. Lifting the matches to the visible surface and accumulating axial phase reaches 36/58. Both accumulate errors when a hand crosses the rim.

## Sensor reference and alignment

[RBO](https://doi.org/10.5281/zenodo.1036660) takes `globe01_o`, `globe02_o` and `globe05_o` supply 283, 255 and 193 original RGB frames. Remove three at each end, take every second frame and crop to rows 48 through 419. Every sixth delivered image after the opening image is scored. All 58 directions use the same rule.

Use the RGB header timestamps in `camera_rgb_camera_info.csv`. Each matches its RGB filename within 0.501 ms. Interpolate the motion-capture orientations by spherical linear interpolation, and the unwrapped joint angle by linear interpolation. Write B(t) for the orientation of the stand in optical camera coordinates, q for the signed joint angle and a for the URDF axle in stand coordinates. The marked direction is

`B(t) Rot(a, q(t) − q(0)) B(0)ᵀ [0, 0, 1]ᵀ`.

The [source excerpts](../solution/records.json) supply these poses for the reference computation. The point is fixed to the sphere and the direction is relative to the moving centre. No translation is added.

## Why these angular limits?

[Timing checks](timing.json) compare the joint-and-stand reconstruction with the relative rotation of the tracked ball marker. The maximum discrepancy is 4.79° and the RMS is 2.22°. These reconstructions share the motion-capture system. Moving the image times by half an original frame in either direction changes a reference by at most 2.21°. The per-point cap of 8° leaves room for this variation. The 4° RMS requirement also limits accumulated drift.

Put `globe.tar.gz` and the three take archives from [the source index](source.json) in one directory. Run `python authoring/replay.py ARCHIVE_DIR` to verify the archive hashes, image mapping, camera data, sampled poses and all 58 directions.

## Blind evaluation

One independent GPT-6.3 Astra xhigh trial received the [prompt](../instruction.md) and released assets in a fresh context. Local computation and image inspection were available. Network use was excluded by instruction, with zero web searches.

**58/58 directions within 8°, maximum 2.72° and RMS 1.23°, reward 1.** Fit a perspective sphere with the cropped intrinsics and lens distortion, aligned map texture across views and jointly refined centres and rotations. The largest change under a separate per-take fit was 0.92°.

A separate prompt-only run scored 0. The [non-image control](sidecar.py) scored 0 (15/58 scored groups). [Run records](runs.json) include the answer hashes and component scores. [Input hashes](manifest.json) identify the exact trial version. The [visual answer](visual.json), [prompt-only answer](text.json) and [non-image answer](sidecar.json) can be regraded with the submitted verifier.

From the task root run `python authoring/regrade.py`. This uses the task's verifier on copies of the saved answers in a temporary workspace.
