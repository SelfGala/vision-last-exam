# When does the heel unload?

At about 58% of the step's total vertical impulse, LA49 and LB42 still load both the heel and the forefoot. LA50 and LB19 have shifted almost entirely onto the forefoot. See LA49 frame 22, LB42 frame 19, and frame 20 in both LA50 and LB19. In those frames, sensor rows 27–44 carry 46.1%, 52.2%, 0.0% and 0.13% of the total load, respectively. The pressure-weighted spread along the foot at this phase is 74.5 and 77.2 mm for the first pair, against 25.7 and 30.7 mm for the second.

![Peak pressure, four stance phases and longitudinal pressure spread for the two walkers](heel.png)

Frames use one-based indices. For the display only, the heat maps use a square-root brightness curve. The dots are estimates on a common impulse grid, so a dot and its nearest recorded frame can differ slightly in phase.

## Replaying the previous solution

The previous task supplied two known walks per foot. Here every walk has a separate ID. We retain the [8925dec registration](https://github.com/SelfGala/vision-last-exam/blob/8925dec8c72c220870e8d247dbcfc52e565df4d3/tasks/forensics-barefoot-pairs-001/solution/solver.py), template search, load normalization and squared distance. With a single walk per ID the within-ID minimum and average each have one input.

| Method on the six sets | Correct links / 275 | Complete walkers / 55 |
| --- | ---: | ---: |
| Five assignments from LA, nine original settings | 234–246 | 33–39 |
| Original default costs, joint assignment over all 15 set pairs | 263 | 49 |
| Full costs, five independent assignments from LA | 248 | 36 |
| Joint, omit load on the recording clock | 260 | 47 |
| Joint, omit load on the impulse grid | 264 | 50 |
| Joint, omit longitudinal spread | 272 | 52 |
| Joint, sort spread values within each step, keep scales fixed | 272 | 52 |
| Joint, all terms | 275 | 55 |

**One swap rules out the correct optimum for all nine original costs.** Fix the other 328 records and exchange LB42 and LB19 between LA49 and LA50. This lowers the sum over all 15 set pairs by 0.665 to 1.233 for every combination of image smoothing in {1, 1.5, 2} and load weight in {0.25, 0.35, 0.50}. Even an exact optimizer of this objective would prefer an incorrect grouping. Including the pressure transfer terms makes the exchange cost **1.041 more** than the recorded grouping. Replacing spread with contact area still admits a cheaper wrong grouping.

**Does the timing matter?** Sort the 32 spread values within each step, preserving every value and keeping all distance scales and other terms fixed. A three-way reassignment of the second left walks for LA48, LA49 and LA50 now lowers the cost by 0.681. Even after recomputing the median scales, the unordered version recovers only 50/55 complete groups.

## Reading a step

1. Mirror the right foot, align the long axis, then search small rotations and translations. Retain absolute size. The peak pressure template records where contact occurred.
2. Sum each frame's pressure and divide by that step's peak sum to get a relative load curve. Compare it both in 20 ms bins and at equal fractions of cumulative load. With a fixed sensor area and frame duration, the scale cancels when computing the fraction of total impulse.
3. On the impulse grid use the early and late centres of pressure to define the heel-to-forefoot axis. Measure the pressure-weighted standard deviation of projected sensor positions in millimetres. A loaded heel and forefoot give a wider distribution than a forefoot bearing the load alone. Compare that spread between slower walks and between faster walks.
4. For every pair of sets divide each distance matrix by its median. Use shape + 0.20 × (clock load + impulse load) + 0.15 × spread. Require the 15 pairwise bijections to agree on every three-set cycle.

[cycles.py](../solution/cycles.py) relaxes the assignments into doubly stochastic matrices and adds violated triangle inequalities. The optimum is integral. Reducing the cost of every unused edge by 0.0001 leaves the same optimum, so every alternative grouping costs more under this model. The check succeeds at spread weights 0.10 and 0.20 as well. Since each grouping's cost is affine in that weight, the winner holds throughout the interval. The source folders establish identity independently.

## Source and controls

[CAD WALK](https://zenodo.org/records/1265420) supplies 24 trials per foot for each of 55 participants. The speed workbook records walking speed separately from the pressure measurement. Rank each person's trials separately for each foot and take the two lowest and the highest speeds, breaking ties by earlier trial number. Apply this rule to every participant. The six sets use independent permutations.

The 500 Hz plate data are integrated into 20 ms bins, normalized by the largest binned pressure per walk, rounded to eight bits and tiled in time order. [source.json](source.json) gives each input's original NIfTI path and SHA-256. [reconcile.py](reconcile.py) reads all 2,640 speed entries, rebuilds every image and reconstructs the 275 links by participant ID. The archive's license notice and the record-level difference are in [NOTICE](../NOTICE).

- Matching numerical suffixes, PNG byte-size ranks or intensity histograms each recovers zero complete walkers. All 330 images contain only IHDR, IDAT and IEND chunks, with unit GCD of observed intensity codes.
- As a stronger scale control, give the matcher the original per-sheet peak pressure. Ranking by this value recovers 0/55 walkers. Ranking by mean load over active bins from the source recovers 1/55.
- [diagnostic.json](diagnostic.json) lists all nine settings and the lower-cost alternatives for the other controls. [runs.json](runs.json) records the blind trials and their input manifest.

## The blind model's last decision

GPT-6.3 Astra xhigh recovered all 275 links in one fresh run with local Python. Its first joint match put LB54 with LA20 and LB40 with LA38. The model reported checking the toe contacts and load curves after its estimates disagreed. It chose LA20 with LB40 and LA38 with LB54.

We checked those comparisons directly on the sheets. The total load peaks in frames 7 and 8 for LA20 and LB40. It peaks in frame 25 for both LA38 and LB54. The minimum between frames 11 and 20, as a fraction of each step's peak, is 0.60–0.62 for the first slow pair and 0.70–0.75 for the second. Their faster passes show the same ordering of dip depths.

![Load curves for the two disputed walkers, measured from the anonymous sheets](decision.png)

The earlier four-set pilot supplied both slow walks together on each side. It scored 165/165 with the same 330 recordings. The released six-set version removes these links. The 53/55 result on [8925dec](https://github.com/SelfGala/vision-last-exam/blob/8925dec8c72c220870e8d247dbcfc52e565df4d3/tasks/forensics-barefoot-pairs-001/authoring/runs.json) used different recordings.

## Reproduction

Run from the task directory with Python 3.11, NumPy, SciPy and OpenCV. The source check alone needs the CAD WALK archive.

```sh
python authoring/check.py
python authoring/evidence.py
python authoring/diagnostic.py
python authoring/reconcile.py /path/to/CAD_WALK_Healthy_Controls_Dataset.zip
python solution/solver.py environment/assets
```
