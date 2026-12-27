# Reconstructing a missing rupture

## Separate the measurement from the estimate

The reference comes from [V7.avi](https://doi.org/10.5281/zenodo.16570932). The intact frame is index 263, followed in this task by 285 through 292. These are zero-based exposure indices in a sequence of 398. No acquisition rate in physical seconds is assumed. The file playback speed is irrelevant.

For the original video, convert the decoded grayscale values to signed integers before differencing. Scan consecutive exposures after 263. At each step count pixels in rows 386 through 431 whose brightness increased by more than 35. The first count reaching 20 is at index 273, with 34 pixels and median column 140. The gap to frame 285 is 12 intervals. The independent key is therefore (140, 12). The signal spans several columns. Its median is reproducible. Even a scan with a 15-pixel count and thresholds from 25 through 40 at the six listed settings finds the same time and column.

This onset marks a visible event on the camera grid. The solid surface can hide the first microscopic tear. We make no claim about an earlier physical nucleation time.

## Estimating the key from only nine images

The soap film retreats in a ring. Near the middle of the projected bubble the upper and lower parts of that ring look like two almost parallel, sloping traces. The tilt carries the lateral direction of retreat. The intact curved outline gives a radius and center, and the dark bottom edge gives the contact height. All coordinates are in pixels, increasing rightward and downward.

1. Detect the intact cap and robustly refine a circle on the nearby edges. The fit gives center (156.68, 313.12), radius 134.25 and contact row 417.
2. Fit two parallel traces to the brighter rim pixels in each later view with a robust loss. The median slope m is about 0.112. Approximating the direction to the original lower pole by the image-plane normal gives the horizontal estimate cx − r m / sqrt(1 + m²). Individual fits range from 139.7 to 143.6. Median aggregation gives 141.79.
3. Convert the upper trace height y at the fitted center column to the angle arccos((y − cy) / r). Fit its change over the eight frames by a line and continue it back to the angle at the contact row. The interval estimate is 11.55. The default integer answer is (142, 12).

The model assumes a nearly spherical cap and approximately uniform angular retreat over this short interval. Flattening at contact and nonuniform film thickness can cause systematic errors. The roughly four-pixel spread of individual horizontal fits, the one-pixel sampling and the visible width of the onset signal motivate a five-pixel tolerance on its median. The largest angular fit residual is equivalent to about 0.09 of a frame. One interval allows for discrete sampling and extrapolation. The residual alone cannot bound all model error, so we also checked the estimate against the withheld recording and varied the fit. Five brightness thresholds crossed with three horizontal half-widths give 15 estimates, all passing, from x = 140 to 142 and age = 11 to 12. A uniform guess over the stated domains can hit at most 33 of 12,320 pairs.

## Trial and reproduction

A fresh GPT-6.3 Astra xhigh agent received only the released images, the prompt and local analysis tools. It tracked the rim and extrapolated toward the contact surface. Its frozen (112, 13) has an acceptable elapsed time. The horizontal error is 28 pixels, outside the allowed five. One valid trial scored 0. The agent reported zero searches and zero network calls under offline instructions on Windows. There was no separate network namespace.

From this task directory, run `python authoring/check.py` to check the input manifest, key derivation, blind prediction and sensitivity. Append a local path to the original `V7.avi` to verify all nine decoded images and recompute every stored crossing from the withheld source. The repository solution only needs the nine images. The verifier also has CLI tests in `authoring/test_predictions.py`.
