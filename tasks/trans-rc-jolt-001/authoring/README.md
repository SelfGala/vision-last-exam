# Which jolt left its trace in each pair of photos?

## Where the decision changes

P035 and P160 form the cheapest competing exchange. Treating each correspondence as a rotation at its own sensor row without a translation model gets 199 joint answers. With both effects, independent minima give 222, then the global allocation gives 228. The full view also passes with 183 features and each 2–6 ms integration adjustment. Cutting the useful height to 800 native rows at 2 or 3 ms loses two matches.

Tracked tree branches and ground features span different rows of a 31.6698 ms readout. For each photo order, integrate angular velocity between the two row exposure times and compare the predicted rotation with the motion of calibrated rays. The remaining parallax must be consistent with forward travel. The best alternative bijection costs 0.453 more, and the smallest wrong-order penalty on the chosen pairs is 2.620.

## Source and labels

The released video frame numbers, gyro samples, clock mapping and mount calibration determine the windows. The earlier-letter labels come directly from the pre-shuffle frame indices.

Take the first two frames of each three-frame block beginning at zero-based frames 36, 39, …, 717 of rccar_barn1. Convert the uncut frame to grayscale and resize it. Estimate the sample period from the finite time vector and use time = sample index × period − released time_offset. Remove the measured gyro bias and rotate into camera axes. Interpolate over −10 through +79 ms relative to each earlier frame. A nominal 4 ms adjustment in the visual solver addresses residual timing error. It never changes the source window or label.

[Zenodo](https://zenodo.org/records/19608739) · `10.5281/zenodo.19608739` · CC-BY-SA-4.0. See `../NOTICE` for credits and `source.json` for the source records.

## Measurement checks

Two files in the source differ in their licensing descriptions. The archive README specifies CC BY-SA 4.0 for the data. The landing page lists CC BY 4.0. The derivative follows the archive’s share-alike terms as recorded in NOTICE.

The timing sweep varies the readout alignment and vertical extent. See `controls.json`.

## Independent evaluation

GPT-6.3 Astra xhigh received the prompt and assets in a fresh context with offline instructions (`web_search = 0`). 228/228 jointly correct. Astra checked both tracking directions. A single exposure time gives 152/228, and allowing translation under that same timing model gives 199/228.

A separate context received only the ten task prompts. This answer scored 0.

`runs.json` records the evaluations. `visual.json` and `text.json` are the answers scored by the verifier.

## Reproduce

From the task root use Python 3.11 with NumPy, SciPy and OpenCV. The raw inertial audit also uses h5py.

```sh
python authoring/check.py
python authoring/diagnostic.py
python authoring/reconcile.py "PATH_TO_SOURCE"
```

The first command checks the frozen inputs and verifier, including both saved predictions. The second reproduces the comparison in `diagnostic.json`. For the last command, set `PATH_TO_SOURCE` to the extracted gopro-imu-dataset directory containing rccar_barn1 and camera_parameters.h5. The source check reads the public records independently of the visual solver.

To run the solver, copy `environment/assets` to an empty work directory, set `VLE_WORKSPACE_DIR` to that copy and run `python solution/compute.py`. The solver writes `answer.json` there. The verifier compares it with `tests/gt.json`. 1 for all 228 correct gyroscope IDs and earlier frame letters. Otherwise 0.
