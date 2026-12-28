# How did a robotic fingertip turn against a tiny engraved bead?

## Where the decision changes

A tracking-only variant that compounds local 3D rotations puts 389 of 446 inside the peak tolerance. Even a linear map from image-plane flow and patch shape fitted to this very trial misses four frames and the RMS gate. In the blind run, the largest error occurs at B090. The supplied masks reveal the patch boundary, while changes of normal direction inside that boundary show the out-of-plane component.

The engraved grooves bend the colored highlights in the contact patch. Seven calibration views relate color and image location to local surface slope, so overlapping patches constrain the relative rotation of the sensor. Solving the overlaps jointly fixes the accumulating drift from the starting frame. The reference reaches 6.94° maximum and 2.64° pooled RMS against 8° and 3°, with the same pass under five, six or seven overlap keyframes.

## Source and labels

The TactileTracking release provides sensor poses from the independent motion-capture rig. The 446 labels come from the rotation blocks of the six released frame transforms.

The bead is fixed to the workbench. bead0 supplies seven frame–slope pairs at 15-frame intervals from frame 0 through 90. The six complete test trials are bead1 through bead6 in order. Retain the measured patch and its 12-pixel context. Each run starts at identity, leaving 446 targets out of 452 frames. Convert true_start_T_currs.npy to axis-angle vectors in degrees. Score the smaller physical rotation between orientations, including the equivalence of opposite quaternion signs.

[Hugging Face](https://huggingface.co/datasets/joehjhuang/TactileTracking) · `joehjhuang/TactileTracking@5a00ee2f17c96db6bb6de03912f254036720850e` · MIT. See `../NOTICE` for credits and `source.json` for the source records.

## Measurement checks

The contact colors are calibrated measurements. With the delivered PNGs, changes of chain weight from 0.5 through 4, and the logged smoothing and noise perturbations, keep the full trajectory within bounds. A cubic color model still meets the 8° peak but misses the RMS gate at 3.23°. The fourth-order model gets 2.64°.

The trial tables give peak and pooled errors. See `controls.json`, `by_trial.json`.

## Independent evaluation

GPT-6.3 Astra xhigh received the prompt and assets in a fresh context with offline instructions (`web_search = 0`). All 446 poses passed, with 5.78° maximum and 2.28° RMS. The model used calibrated slopes, engraving and local curvature. In-plane optical flow puts only 177 poses inside 8°.

A separate context received only the ten task prompts. This answer scored 0.

`runs.json` records the evaluations. `visual.json` and `text.json` are the answers scored by the verifier. `iterations.json` records all 3 tested versions of this idea, each with one successful visual run.

## Reproduce

From the task root use Python 3.11 with NumPy, SciPy and OpenCV.

```sh
python authoring/check.py
python authoring/diagnostic.py
python authoring/reconcile.py "PATH_TO_SOURCE"
```

The first command checks the frozen inputs and verifier, including both saved predictions. The second reproduces the comparison in `diagnostic.json`. For the last command, set `PATH_TO_SOURCE` to the normalflow_dataset directory with bead0 through bead6. The source check reads the public records independently of the visual solver.

To run the solver, copy `environment/assets` to an empty work directory, set `VLE_WORKSPACE_DIR` to that copy and run `python solution/compute.py`. The solver writes `answer.json` there. The verifier compares it with `tests/gt.json`. 1 for 446 relative rotations with maximum geodesic error at most 8 degrees and pooled RMS error at most 3 degrees. Otherwise 0.
