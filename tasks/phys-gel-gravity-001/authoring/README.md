# Reading gravity from a gel profile

## What changed

The original ten photographs used a single dose and flow setting. This set covers all 44 side-view recordings in [VIP-DROP2](https://zenodo.org/records/15806543). Each of the 22 experimental settings occurs once in flight and once on the ground. `setups.json` gives the four optical groups, a conservative lower limit for tracing the surface, and no pair identities.

### Can a ruler solve it?

I reproduced the width test from [the review](https://github.com/vision-last-exam/vision-last-exam/pull/355#pullrequestreview-6530183948). In each column subtract row 10, take the absolute difference, and use the distance between the first and last pixels over threshold. Rank the narrower half of each setup as flight. All row numbers are zero-based.

| Measurement | Old, out of 10 | Revised, out of 44 | Revised with true pairs supplied |
|---|---:|---:|---:|
| Row 116, threshold 30 | 10 | 24 | 30 |
| Median over rows 110–120, threshold 20 | 10 | 22 | 24 |
| Same, 25 | 10 | 26 | 34 |
| Same, 30 | 10 | 22 | 30 |
| Same, 35 | 10 | 24 | 34 |
| Same, 40 | 10 | 22 | 30 |

**P23 and P06** have the same optics, 0.45 wt% Carbopol, L3 dose setting and 4.77 mL/s flow rate. At row 116 the flight image P23 spans 228 pixels and ground image P06 spans 202. The direction also reverses with a local edge measurement that suppresses gradual backlight changes (173 vs 113 pixels). The cap scores are 0.633 and 0.411.

Height alone gets 32/44. Height over full span gets 40/44. Dividing height by width at 17 fractions of the profile height peaks at 42/44. A separate two-line edge measurement also peaks at 42/44 across 216 combinations of threshold, row fraction and plate position. These are image-processing controls.

## What resolves it?

Gravity promotes lateral spreading while yield stress lets a mound retain its shape. Trace the two shoulders outside the nozzle using local gradients. Treat the halves as half-rings around the nozzle and integrate the part above one third of shoulder height. The cube root of this cap volume gives a length proxy L. The score is cap height divided by L.

**P27 and P15** illustrate why size matters. Both are in setup C. P27 in flight scores 0.325, below P15 on the ground at 0.444. Their lengths are 25.5 and 61.5 pixels. Sorting C by length separates a small pair (P27, P08) from the remaining 12. Within the small pair P27 exceeds P08 at 0.129. The other group has a lowest flight score of 0.583.

Within each setup, split the size ordering at a greater than twofold jump in estimated cap volume after an even count. The resulting bands preserve all 22 true pairs. Rank the higher half of each band as flight. The eight splits are strict, with the smallest gap between P07 (0.4481) and P36 (0.4272). Omitting the size step gives 42/44.

The reference gets 44/44 in all 27 combinations of Gaussian smoothing (0.7, 0.9, 1.1 px), gradient threshold offset (−2, 0, +2) and lower row offset (−2, 0, +2 px). Volume factors 1.75 and 2.25 also pass all 27. At 2.5, 26 of 27 pass. Shifting all 44 source frames forward by one through five frames also gives 44/44 at every offset, with a minimum gap of 0.0206. Row 116 gives 24, 24, 26, 24 and 24 correct on these same shifts.

## Source and sampling

Each label comes from the original per-run JSON field `g` (0 flight, 1 ground). Pair members share all other recorded fields and the same camera suffix. The [experiment](https://arxiv.org/abs/2507.04379) also provides a processed table. In its 17 matched settings the height-to-span ratio is higher in flight.

A, B, C and D correspond to the suffix families c2…E, c2…W, c3…E and c3…W. To include earlier deposition I selected all four A pairs and the low-concentration L3 pair in C (P08/P27) at 24% of file bytes. The other 17 pairs use 50%. Both runs in each pair use the same rule. Take the first picture in the next complete Matroska cluster at or after that offset. These byte positions select frames and do not measure elapsed time.

`source.json` records the offsets, original checksums, frame hashes and metadata. Rotate upright and center on the nozzle and plate. Use one crop size per optical group, preserve aspect ratio and apply one brightness gain. All PNGs are grayscale. `inputs.json` fixes the released input hashes.

## Blind trials

Two independent GPT-6.3 Astra xhigh agents received the same 46 inputs in fresh contexts with local tools and no web search. Both estimated volume from the profiles. The first also looked at refraction around the nozzle. The second checked nozzle alignment, lighting and plate reflections.

| Run | A | B | C | D | Total | Reward |
|---|---:|---:|---:|---:|---:|---:|
| `blind.json` | 6/8 | 6/8 | 14/14 | 14/14 | 40/44 | 0 |
| `blind_repeat.json` | 8/8 | 8/8 | 14/14 | 14/14 | 44/44 | 1 |

The first run missed P07 and P36, the closest matched pair, and P40 and P43 from two other pairs. A prompt-only run got 22/44 and reward 0 (`text_only.json`). All 46 cyclic and alternating order controls scored 0. Two earlier trials using only the 50% sampling point got 44/44 each.

## Reproduce

Run from the task directory with Python, NumPy, SciPy and OpenCV. The first command sees only the released assets. Add `--legacy /path/to/old/task` to the third command for the original ten pictures at commit `5436a85`.

```sh
python solution/solver.py environment/assets
python authoring/check.py
python authoring/controls.py
python authoring/test_predictions.py
```

The metadata check needs just `metadata.tar.gz`. The pixel check also needs the listed MKVs and FFmpeg. Omit the IDs to rebuild all 44. The third command checks the next five frames in all 44 MKVs. The last command checks the independent experimental trend with h5py.

```sh
python authoring/rebuild.py /path/to/archive --metadata-only
python authoring/rebuild.py /path/to/archive P23 P06 P27 P08
python authoring/nearby.py /path/to/archive
python authoring/profiles.py /path/to/vipdrop2-carbopol.h5
```
