# Same pose, different sleepers

On [upper sheet 02](../environment/assets/U02.png), volunteers 52 and 58 made similar adjustments. The two candidate records on [lower sheet 02](../environment/assets/D02.png) are slots 12 and 16. A fit that treats the volunteers alike prefers the swapped assignment by 0.03588 cost units. Estimating each volunteer's response from the other 27 poses puts **52 → 12 and 58 → 16** ahead by 0.11067. The independent model named this same pair as the hardest to separate.

## What changed

The earlier sheets compared 28 poses of one volunteer using 32 perimeter sites. Every sheet now compares 60 volunteers in the **same pose**. The two lower strips provide 24 sites, with no measurements across the head or foot of the bed. The original 1,680 movements are all present. The same anonymous upper slot recurs across poses and each lower sheet has its own random order.

## What resolves the pairs

Start with a spread of the upper pressure map at the bed edges. Use provisional pairs from the other poses to fit a transfer between the mats. The remaining error includes a repeatable offset for each volunteer. Estimate it from the other poses, then score average pressure, the net movement and the middle adjustment separately using their residual covariances. Assign each lower record once and refine the fit.

| Estimate on the new sheets | Correct out of 1,680 |
| --- | ---: |
| Best of 36 direct spreading settings with one-to-one assignment | 1,332 |
| Previous solver adapted to the new layout and 24 sites | 1,624 |
| Joint scores, choosing a lower record for each upper independently | 1,621 |
| Omit the volunteer-specific correction | 1,658 |
| Omit the two changes and retain only the average | 1,678 |
| Full fit and one-to-one assignment | 1,680 |

For each final cost matrix, forbid each chosen edge in turn and solve again. Every alternative must omit at least one chosen edge. All 28 matrices have a positive gap to the next assignment, with the smallest on sheet 02. [diagnostic.json](diagnostic.json) lists the competing slots and costs. Rebuilding the means from the first eight or last eight samples of every burst also recovers every pair.

## Measurements

[PoPu](https://github.com/rdionisio1403/PoPu) recorded the same volunteer above and below the mattress during three states of each pose. The [dataset paper](https://doi.org/10.3390/data8070120) describes the protocol. The two records share a participant, pose, adjustment index and ordered snapshot IDs. These identifiers determine the pairs before any pressure calculation.

Use the 28 lying positions of all 60 volunteers. Join all 50,400 snapshot pairs. Four lower snapshots have 71 readings. Drop both records in each of those pairs, reverse the lower row order and average each burst to tenths. Take the first and last columns of the lower array. The file hash, four exclusions and slot orders are in [source.json](source.json). The data are CC0-1.0.

## Independent evaluation

GPT-6.3 Astra xhigh solved the previous version and scored **1,680/1,680** in one fresh run on this revision (`web_search = 0`, offline by instruction). It estimated the relative mat alignment, compared the average and changes, then used the recurring upper slots to correct across poses. A separate prompt-only run got 22. Using matching slot numbers alone got 23. Both controls scored 0. [runs.json](runs.json) records these evaluations. [iterations.json](iterations.json) distinguishes earlier inputs.

## Reproduction

From the task root with Python 3.11, NumPy, SciPy and OpenCV, run

```sh
python authoring/check.py
python authoring/diagnostic.py
python authoring/reconcile.py PATH_TO_ARCHIVE_DIRECTORY
```

The first two commands check the input hashes, verifier, saved predictions and the comparison above. The last command reads `PoPu_data_no_segments.zip` to verify every ID join, pixel and label, then tests the two shorter bursts.
