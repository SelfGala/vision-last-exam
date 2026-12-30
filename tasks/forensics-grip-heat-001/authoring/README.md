# Can the warmth on a cup put the fingers back in place?

## Where the decision changes

The cup provides the strongest evidence for S23. With the primary registration settings, omitting that object moves S23 to second place. With the alternate settings it stays first. Even when given the correct set, coarse alignment alone has a maximum tip error of 78.78 mm, or 21.84 mm with the alternate settings. The final placement has to explain the depth of the joints relative to the heated skin.

Fuse the six registered depth and heat views of each object, then rotate and translate the candidate skeletons to put fingers near warm patches with little penetration. The combined score ranks S23 above S03 by 0.129, although the hammer alone ranks S23 fourteenth. Refining the grips puts all 20 tip centers within 14.44 mm, with RMS below 8.55 mm, for limits of 20 and 12 mm. A second set of registration parameters selects the same set.

## Source and labels

ContactPose full28_use supplies the measured heat maps and recorded 3D hand joints in each object frame. Labels are the recorded distal joint centers after the published origin change. The registration solver never produces the labels.

Take all 33 sets with valid single right-hand records for these four objects and average reprojection error at most 10 per hand. Retain the within-hand geometry in local axes. The orthographic images have 1 mm pixel pitch, with a separate surface coordinate for each view. Convert the recorded joints at indices 4, 8, 12, 16 and 20 from meters to millimeters and subtract each stored object origin.

[ContactPose](https://github.com/facebookresearch/ContactPose) · `facebookresearch/ContactPose full28_use` · MIT, CC-BY-3.0, CC-BY-4.0. See `../NOTICE` for credits and `source.json` for the source records.

## Measurement checks

The thirty-three sets are alternatives for one four-object case. The task asks about the recorded pose among these candidates. Reprojection error, thermal spread and the offset from a warm patch to a joint all matter to the spatial tolerances.

## Isolated rerun

The [new prediction](isolated.json) selects the recorded set **S23**. All 20 fingertips are within 20 mm of the tracked joint centers. The largest Euclidean error is 8.41 mm for the index finger on the phone and the RMS across all 20 is 4.49 mm (`reward = 1`). The model reconstructed the thermal surfaces, fitted all 33 sets and refined each grip against the contact patches.

| Error (mm) | Thumb | Index | Middle | Ring | Little |
| --- | ---: | ---: | ---: | ---: | ---: |
| Cup | 4.33 | 3.01 | 3.03 | 2.95 | 2.93 |
| Wine glass | 4.37 | 3.89 | 3.53 | 3.68 | 4.29 |
| Phone | 4.26 | 8.41 | 5.71 | 6.56 | 6.54 |
| Hammer | 1.89 | 0.93 | 3.48 | 4.72 | 4.95 |

Run `python authoring/check.py --per-tip` for the 20 errors as CSV. The verifier applies the 20 mm maximum and 12 mm RMS limits before rounding.

The rerun used a fresh GPT-6.3 Astra xhigh session in Codex CLI with Python enabled. The agent received `instruction.md` and the released assets. Windows MXC blocked outbound traffic from the shell and its child processes (`sandbox_workspace_write.network_access=false`). Web search was disabled and `approval_policy="never"` prevented escalation.

Before opening the inputs, the first Python command checked `CODEX_SANDBOX_NETWORK_DISABLED=1` and attempted a TCP connection to `1.1.1.1:443`. Windows denied it with `WSAEACCES` (10013). [runs.json](runs.json) records the launch flags, probe output, input manifest and answer hash.

The [original run](visual.json) also selected S23 and passed with a maximum error of 8.83 mm and RMS of 5.39 mm. Only the command that saved the completed answer ran outside the original sandbox. The [prompt-only answer](text.json) scored 0 and still chose the wrong set after restoring the object keys. [iterations.json](iterations.json) lists the five input versions tested during development.

## Reproduce

From the task root use Python 3.11 with NumPy, SciPy and OpenCV.

```sh
python authoring/check.py
python authoring/diagnostic.py
python authoring/reconcile.py "PATH_TO_SOURCE"
```

The first command checks the frozen inputs and verifier, including the original, isolated and prompt-only predictions. The second reproduces the comparison in `diagnostic.json`. For the last command, set `PATH_TO_SOURCE` to the directory containing grasps.zip and contact_maps.zip. The source check reads the public records independently of the visual solver.

To run the solver, copy `environment/assets` to an empty work directory, set `VLE_WORKSPACE_DIR` to that copy and run `python solution/compute.py`. The solver writes `answer.json` there. The verifier compares it with `tests/gt.json`. 1 if the set ID is correct, each of 20 fingertip errors is at most 20 mm and their RMS is at most 12 mm. Otherwise 0.
