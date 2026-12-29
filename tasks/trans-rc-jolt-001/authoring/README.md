# Finding a missing frame in a continuous motion record

## Two photos rule out a tempting match

The best independent fit for P079 is T1 frame 229, `DAC-B`. It places B at 233. P068 fits T1 frame 232, `DCB-A`, which places C at 233. Look at the ladder on the right. Two different photographs cannot both be that frame.

| P079 B | P068 C |
| --- | --- |
| ![P079 B](../environment/assets/burst/P079_B.jpg) | ![P068 C](../environment/assets/burst/P068_C.jpg) |

Keeping P068 and moving P079 to T4 frame 274 costs 0.2693. Moving P068 to its next placement costs 1.348. T1 and T4 are separate passes through this playground.

## What changes the answer

Track image features across the six pairs in a burst. For each track, integrate the gyro between the two exposure times given by its image rows. After compensating for rotation, the two rays and camera translation should lie in one plane. Scene points must have positive depth. Over four frame intervals the translation direction is approximately shared, so the fit combines a per-pair estimate with one across the burst.

The initial search scores 3,615 starts × 24 orders × 3 gaps. Each burst retains 180 candidates for full rotation integration and translation fitting. The allocation excludes repeated uses of a source frame. The cheapest different compatible solution among these candidates moves P012 from T1/532 `BAC-D` to T1/455 `D-CAB` and increases the cost by 0.7860.

| Model on the same bursts | Independent | With frame conflicts resolved |
| --- | ---: | ---: |
| Rotation alone | 88 | 89 |
| Forward motion as in the RC-only task | 73 | 76 |
| Common exposure time for all rows | 102 | 101 |
| Row times, translation fit per pair | 108 | 109 |
| Row times and shared motion | 110 | 111 |
| Same model, 23 px tracking window and 175 tracks instead of 21 and 150 | 110 | 111 |

A fresh tool-enabled GPT-6.3 Astra xhigh run reached **111/111**. The most accurate coarse ranking gave 109 and the pairwise refinement gave 110. That refinement made exactly the P012 error above. The final fit followed common scene points through all four images with a shared depth per track and smooth translation. `intermediate.json` records the two intermediate predictions from this one run. Both prompt-only and sensor-only controls scored 0/111.

## Source and synchronization

[GoPro-IMU](https://zenodo.org/records/19608739) supplies the four videos, IMU samples and calibrations. The original frame indices and the recorded shuffle define every answer. T1 is playground3 (30 bursts), T2 rccar_barn1 (24), T3 barn3 (37) and T4 playground1 (20).

`selection.py` uses the release's linear sensor clock. After setting aside one second at each end, consider every five-frame start within complete 30-frame blocks. Require RMS angular displacement change of at least 0.003 rad across three readout phases. Within each eligible block use the lowest hash of the recording name and start, then independently randomize the interior omission, photo letters and burst IDs. No solver predictions enter selection.

The raw sensor timestamps have occasional jumps. `clock410.py` fits a clock on each uninterrupted interval and estimates one trigger offset per recording from adjacent frames outside all five-frame bursts. The 57, 48, 71 and 33 calibration pairs yield +15, 0, +1 and −2 ms respectively. For logger time t, the CSV samples corrected sensor time t plus that offset. The offsets leave the frame numbers unchanged.

## Reproduce from the task directory

```bash
python authoring/check.py
python authoring/diagnostic.py
python authoring/reconcile.py /path/to/gopro-imu-dataset
```

The first two use the packaged files. The last also needs h5py and the extracted source. It checks source hashes, sampling, disjoint calibration frames, clock corrections, CSV values, photos and all 111 labels.
