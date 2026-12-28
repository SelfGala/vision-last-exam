# Can you put 84 walnut halves back in their own shells?

## Where the decision changes

Independent best-shell choices recover 23 of 84 pieces. Respecting capacity alone gives 69. Picking the best pair for each shell independently gives the right two halves for only 16 shells. The reference constrains the halves to lie on opposite sides of a shared cut plane and assigns every half once. With the delivered masks, the minimum unused reduced cost is 0.92377 and the smallest increase for rotating a chosen pair outside the allowed angle is 7.4568 cost units.

Each triptych shows the shell walls and internal partitions at three heights, or the corresponding sections of one kernel half. Rotate and translate the halves together about a shared cut plane, penalizing clashes with the shell, its partitions and the exterior. Each shell takes one pair and every piece must be used once. A dual check gives a unique cover among 146,412 triples on the 3° grid, with all 84 orientations within 2.58° of their recorded angles under a 10° gate.

## Source and labels

Two CT acquisitions of every one of the 42 CWI specimens supply the shell and kernel masks. The specimen IDs and the recorded digital split and rotation transforms give the answers.

Use all 42 specimens and the parallel reconstructed slices 200, 250 and 300, at a source pitch of 0.1 mm. Extract walls and internal septa from FDK position 1 and edible tissue from position 3. Search a plane through the kernel that cuts little tissue while balancing the sides. Digitally omit a strip about 0.8 mm wide, put both cut faces on the vertical midline and recenter each piece vertically. Rotate the shell as a unit. The delivery pitch is 0.2 mm. Shell occupancy is thresholded at 80/255 and kernel occupancy at 128/255.

[Zenodo](https://doi.org/10.1038/s41597-019-0235-y) · `2686726,2686971,2687387,2687635,2687897,2688112` · CC-BY-4.0. See `../NOTICE` for credits and `source.json` for the source records.

## Measurement checks

The first grayscale version retained interpolation cues. That blind solver read grid orientation and cut edges. The current files are one-bit masks with new IDs. Repeating the geometric fit with 2°, 3° and 4° search steps recovers every shell. The uniqueness check applies to the stated discrete fit. The source transforms independently specify the continuous target.

## Independent evaluation

GPT-6.3 Astra xhigh received the prompt and assets in a fresh context with offline instructions (`web_search = 0`). 84/84, worst angle error 2.85°. The model compared the three sections, checked cut-edge patterns and tested reversed orientations. Allowing two independent pieces per shell gets 69/84.

A separate context received only the ten task prompts. This answer scored 0.

`runs.json` records the evaluations. `visual.json` and `text.json` are the answers scored by the verifier. `iterations.json` records all 2 tested versions of this idea, each with one successful visual run.

## Reproduce

From the task root use Python 3.11 with NumPy, SciPy and OpenCV.

```sh
python authoring/check.py
python authoring/diagnostic.py
python authoring/reconcile.py "PATH_TO_SOURCE"
```

The first command checks the frozen inputs and verifier, including both saved predictions. The second reproduces the comparison in `diagnostic.json`. For the last command, set `PATH_TO_SOURCE` to the common parent of the extracted Walnut1 through Walnut42 directories. The source check reads the public records independently of the visual solver.

To run the solver, copy `environment/assets` to an empty work directory, set `VLE_WORKSPACE_DIR` to that copy and run `python solution/compute.py`. The solver writes `answer.json` there. The verifier compares it with `tests/gt.json`. 1 if all 84 shell IDs are correct and circular angle errors are at most 10 degrees each. Otherwise 0.
