# Reuniting left and right pressure prints

## Independent answer

[The CAD WALK Healthy Controls Dataset](https://doi.org/10.5281/zenodo.1265420), Booth, Keijsers, Huysmans and Sijbers (2018), groups left and right measurements by pseudonymous study record. We use one contiguous block, C01 through C18, with trial 01 from each foot. The two trial numbers need not designate a single simultaneous step. The only association used for truth is membership in the same directory. No original demographics are needed.

The archive is `CAD_WALK_Healthy_Controls_Dataset.zip`, published MD5 `ffc25e920f16e757bb3dbc3fe86b0410`. The record metadata and the enclosed Readme differ on licensing. The derived maps retain the stricter CC BY-NC-SA 4.0 terms from the Readme. See NOTICE.

For each 64-bit NIfTI pressure array, take the peak of each cell over time. Reverse the two spatial axes to put toes at the top. Center on a 48 by 36 pad, round 65535 times the ratio to the foot's maximum and replicate each value into 9 rows by 6 columns for the original 7.62 by 5.08 mm cell. These are measurements with a linear display transform. There is no artificial deformation, matching mark or simulated opposite foot. Source paths and per-record digests are in `source.json` outside the agent environment.

## Can the public images recover the pairing?

Mirror the right prints and rotate the long axes of the contact regions to vertical while preserving absolute size. Compress the large pressure range to include weak toe contacts. After mild smoothing, compute normalized spatial correlations with a search over small rotations and integer shifts. For each left print, taking its single best match independently uses only 15 distinct right prints. The global assignment must instead use all 18 right prints.

The best score totals 17.497614. Forbid one selected pair at a time and re-optimize. Every different assignment is covered by at least one exclusion, so the best competitor, 17.474907, certifies a strict gap for this objective. The following three settings all recover the archive pairing.

| Power | Gaussian sigma | Winning margin |
|---|---|---|
| 0.25 | 1.5 | 0.022707 |
| 0.20 | 1.0 | 0.024447 |
| 0.32 | 2.0 | 0.018571 |

The unit of sigma is a pixel on the downsampled comparison grid. These parameters were examined on these records before the blind trial. This is an existence check for one finite puzzle. Feet from other cohorts may be less symmetric. There is no claim of general biometric identification. A uniformly random permutation succeeds with probability 1/18!.

## Frozen blind trial

A new GPT-6.3 Astra xhigh agent received only the released instructions and 36 PNGs in a fresh conversation. Local Python image analysis was allowed. It reported zero searches and zero network calls. Network use was forbidden by instruction without separate OS-level isolation. No model feedback was given.

The agent mirrored and aligned the footprints, considered pressure quantization, toe and heel geometry, arch shape and regional loading, then used a global assignment and checked uncertain matches. The JSON in `blind.json` is a valid permutation. It sends L03, L09 and L18 respectively to R07, R10 and R04. The source grouping gives R04, R07 and R10. The error is a cycle in the visual association, with all other pairs correct. Reward 0.

## Reproduction

From the task root with Python, NumPy, OpenCV and SciPy:

```sh
python solution/solver.py environment/assets
python authoring/check.py
python authoring/check.py /path/to/HealthyControls
```

The first command only sees the PNGs. The second checks source grouping, all three assignments and the blind result. The optional third also checks SHA-256 digests and independently reconstructs the 36 images from the original NIfTI files. Source media are unnecessary for evaluation.
