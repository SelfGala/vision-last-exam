# Can one second of ripples tell which way a robot carried a cup?

## Where the decision changes

C01, C13 and C15 come from M09, M11 and M13. These commands have identical time, x and y columns. C01 and C13 begin with similar tilts but end at about +15.5 and +24.6 mm-equivalent. Their closest exchange raises the model cost by 0.086. In all, ignoring vertical drive leaves two triplets and one pair interchangeable, at least 72 permutations. The forced model gets 13 independent minima right. The one-use constraint resolves the other two.

The outer 22 columns on each side of each panel give signed surface tilt, and the highest part of the silhouette gives a second trace. In a first-mode slosh model, horizontal acceleration forces the wave while vertical acceleration changes the restoring term through g + a_z. Searching excerpt starts and matching all 15 responses gives one optimum, separated from the next permutation by 0.086 in summed loss. The same pairing wins at all 36 tested combinations of damping, natural frequency and crest weight.

## Source and labels

The original MP4 and command CSV share a trial name in the authors’ archive. These names fix all 15 labels before the surface model is applied.

Use all 15 video and command stems. The camera is fixed to the moving cup. Resize the source to 480 × 270, average the blue and green channels and take columns 144–401. Trigger on the first absolute edge tilt above 4 relative to the first ten frames. Begin 36 frames later. A continuous dark-edge path, referenced to the first eight frames, gives the 24 delivered silhouettes. The CSV values are the commanded accelerations.

[Zenodo](https://zenodo.org/records/18800898) · `10.5281/zenodo.18800898` · CC-BY-4.0. See `../NOTICE` for credits and `source.json` for the source records.

## Measurement checks

The 32-frame development offset allowed an RMS ranking to separate all repeated families once their memberships were supplied. I changed the global offset to 36 and reshuffled both banks. Every trial stayed in the task. At this offset the nominal segmentation passes all 12 damping and frequency pairs including each one-frame shift. Across three segmentation thresholds, three frame offsets and twelve model settings, 93 of 108 runs pass. Failures concentrate at a different edge threshold. The silhouette is fixed for scoring.

The offset sweep lists the segmentation and timing variants. See `offsets.json`.

## Independent evaluation

GPT-6.3 Astra xhigh received the prompt and assets in a fresh context with offline instructions (`web_search = 0`). 15/15. The model fitted a driven slosh response and searched the unknown start times. Even given the three repeated horizontal families, the best of 16 single-statistic rankings places only 6 of their 8 trials.

A separate context received only the ten task prompts. This answer scored 0. The text was identical at both offsets, so the same prompt-only answer was also graded on the second shuffle.

`runs.json` records the evaluations. `visual.json` and `text.json` are the answers scored by the verifier. `iterations.json` records all 2 tested versions of this idea, each with one successful visual run.

## Reproduce

From the task root use Python 3.11 with NumPy, SciPy and OpenCV.

```sh
python authoring/check.py
python authoring/diagnostic.py
python authoring/reconcile.py "PATH_TO_SOURCE"
```

The first command checks the frozen inputs and verifier, including both saved predictions. The second reproduces the comparison in `diagnostic.json`. For the last command, set `PATH_TO_SOURCE` to the extracted Dataset_MUBO_Paper directory containing Videos and Trajectories. The source check reads the public records independently of the visual solver.

To run the solver, copy `environment/assets` to an empty work directory, set `VLE_WORKSPACE_DIR` to that copy and run `python solution/compute.py`. The solver writes `answer.json` there. The verifier compares it with `tests/gt.json`. 1 for all 15 exact clip-to-command pairs. Otherwise 0.
