# Reconstruction of the six takes

Kshirsagar, Fortuna, Xie and Hoffman recorded transfers with synchronized motion capture and video. The original data are at [Zenodo](https://doi.org/10.5281/zenodo.7767535). The [data paper](https://doi.org/10.1016/j.dib.2023.109277) describes the experiment. No names or measurements of the participants are needed.

## Independent answer key

The source directory is `Bimanual Handovers Dataset/P11_P12`. The directory contains Kinect footage and a motion capture CSV for each take. In each of six selected two-handed exchanges, the two views use exactly the same source file and nine exposures. Pair the identical source names and frame windows in `source.json` to recover the key without any optical flow. All six source hashes are distinct. The choice of takes was screened for a recoverable motion signal.

To locate the exchange, find the first and last zero-based data rows in `OptiTrack_Global_Frame` marked transfer for both actors. The center video frame is the nearest integer to the sum of those two indices divided by eight, with ties rounded to even. The rates are 120 Hz and 30 fps. Use that center and four frames on each side. This centers the crop near the transfer. One edge frame can extend beyond the common transfer interval. The pairing depends only on the exact shared exposures.

The two nonoverlapping regions start at x = 585 and x = 1058 in the original Kinect_1 video, with y = 185, width 178 and height 230. The grayscale image is the truncated channel mean. A soft mask computed from nearby dark pixels attenuates the brighter background. Keep the top 154 rows, smooth with sigma 3 pixels and round intensities to multiples of 8. Encode losslessly with FFV1, without audio or original filenames. See `process` in `check.py` for the precise transform.

## Why the images suffice

During joint support, the two arms transmit part of the same vertical motion. Reflect the receiver horizontally to put its upper sleeve in the same region as the giver's. In each clip use dense flow restricted to the dark sleeve interior toward the exchange, then average its vertical component at each of the eight frame transitions. Center and normalize each sequence to remove differences in drift and amplitude. Sum pairwise correlations for each bijection.

The best total on the release was 4.817515 and the next was 4.775447. Changing the flow window from 27 to 23 or 31 pixels, or the upper sleeve region from 100 to 95 or 105 rows, gives the same complete assignment. This establishes a unique optimum for this measurement on this example. Other handovers need not show the same coupling. Picking a permutation uniformly would succeed once in 720 trials.

## Development and blind trial

Earlier, distinct pilots preserved more room detail or high-frequency compression changes. Fresh agents could exploit them to solve those versions. The released version uses stronger smoothing, coarse intensities and a new shuffle. It received one trial with a fresh GPT-6.3 Astra xhigh agent given only `instruction.md` and the twelve clips, local analysis tools and no answer feedback. It reported zero searches and zero network calls. This was an instruction-restricted run on Windows. There was no OS network isolation.

The agent used sleeve edges, markers, heights and residual changes in intensity. Such residuals may still help with some pairs. It interchanged Give03 and Give06, the two cases it was least certain about. The prediction in `blind.json` is a complete permutation. Its reward is zero. One failure does not establish a general failure rate.

## Reproduction

Run `python authoring/check.py` from this task folder to check the input hashes, source pairing, five solver settings and frozen prediction. To compare every decoded frame against the original, append the path to the extracted `P11_P12` folder. Only the matching Kinect_1 MP4 files and OptiTrack_Global_Frame CSV files are needed. The offline solution uses only the twelve released clips.
