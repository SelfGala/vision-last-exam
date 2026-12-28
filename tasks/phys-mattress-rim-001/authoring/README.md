# Can the edge of a mattress tell how someone shifted in bed?

## Where the decision changes

In session 44, U44_19 belongs to D44_25 and U44_23 to D44_14. The closest two-tile swap changes the static cost by −0.01810 and the endpoint cost by −0.00520. The middle adjustment adds +0.02701, leaving the true match ahead by 0.00371. Omitting the middle term loses four assignments. A static fit alone loses 17. The input measurements fix the pairings independently of these small model margins.

The edge sensors retain a spatially spread version of the pressure above them. Use coarse matches from other sessions to estimate that transfer, then compare the static profile, the net shift and the intermediate departure separately. A one-to-one minimum-cost assignment gives all 1,680 matches, with a positive gap in each session. In session 44 the middle state reverses the closest swap, which the static profile and net motion both favor.

## Source and labels

The two layers in PoPu share participant, position, adjustment index and snapshot IDs. The label joins use those records across all 60 volunteers and 28 movements each.

Use all 60 participants and the 28 lying positions, each sampled in three states. Match the ten snapshot IDs of each state exactly across sheets. Four of the 50,400 pairs contain 71 instead of 72 lower readings. Remove those four samples on both sides. Reverse the row order of the lower mat, average the remaining readings to tenths and retain its 32 perimeter positions. Shuffle each sheet independently and keep all 1,680 movements.

[GitHub](https://github.com/rdionisio1403/PoPu) · `rdionisio1403/PoPu@1697f83c1d76b53ccdfc213b7ca4f113fa63b645` · CC0-1.0. See `../NOTICE` for credits and `source.json` for the source records.

## Measurement checks

The full allocation passes when each burst is restricted to its first eight or its last eight samples. Alternating half-bursts each miss two matches. Raising the compression exponent from 0.50 to 0.55 or 0.60 also loses two. The closest pair and these sensitivities are available in the authoring records.

The extra tables include the cost of the next assignment in each session. See `ablation.json`, `alternatives.json`, `sensitivity.json`, `spread.json`.

## Independent evaluation

GPT-6.3 Astra xhigh received the prompt and assets in a fresh context with offline instructions (`web_search = 0`). 1,680/1,680. The model learned a cross-session pressure map and solved the one-to-one allocations. The best of 5,184 direct spreading settings missed six movements.

A separate context received only the ten task prompts. This answer scored 0.

`runs.json` records the evaluations. `visual.json` and `text.json` are the answers scored by the verifier. `iterations.json` records all 2 tested versions of this idea, each with one successful visual run.

## Reproduce

From the task root use Python 3.11 with NumPy, SciPy and OpenCV.

```sh
python authoring/check.py
python authoring/diagnostic.py
python authoring/reconcile.py "PATH_TO_SOURCE"
```

The first command checks the frozen inputs and verifier, including both saved predictions. The second reproduces the comparison in `diagnostic.json`. For the last command, set `PATH_TO_SOURCE` to the directory containing PoPu_data_no_segments.zip. The source check reads the public records independently of the visual solver.

To run the solver, copy `environment/assets` to an empty work directory, set `VLE_WORKSPACE_DIR` to that copy and run `python solution/compute.py`. The solver writes `answer.json` there. The verifier compares it with `tests/gt.json`. 1 for all 1680 exact upper-to-lower tile correspondences. Otherwise 0.
