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

## Independent evaluation

GPT-6.3 Astra xhigh received the prompt and assets in a fresh context with offline instructions (`web_search = 0`). Correct set and 20/20 within bounds, maximum 8.83 mm and RMS 5.39 mm. The model reconstructed the surfaces, searched 33 pose sets and refined contact using finger radii and penetration costs.

A separate context received only the ten task prompts. This answer scored 0. Restoring the guessed object keys leaves the wrong set.

`runs.json` records the evaluations. `visual.json` and `text.json` are the answers scored by the verifier. `iterations.json` records all 5 tested versions of this idea, each with one successful visual run.

## Reproduce

From the task root use Python 3.11 with NumPy, SciPy and OpenCV.

```sh
python authoring/check.py
python authoring/diagnostic.py
python authoring/reconcile.py "PATH_TO_SOURCE"
```

The first command checks the frozen inputs and verifier, including both saved predictions. The second reproduces the comparison in `diagnostic.json`. For the last command, set `PATH_TO_SOURCE` to the directory containing grasps.zip and contact_maps.zip. The source check reads the public records independently of the visual solver.

To run the solver, copy `environment/assets` to an empty work directory, set `VLE_WORKSPACE_DIR` to that copy and run `python solution/compute.py`. The solver writes `answer.json` there. The verifier compares it with `tests/gt.json`. 1 if the set ID is correct, each of 20 fingertip errors is at most 20 mm and their RMS is at most 12 mm. Otherwise 0.
