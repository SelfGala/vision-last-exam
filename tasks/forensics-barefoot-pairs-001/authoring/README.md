# Reuniting opposite feet across 18 walkers

## Three prints that look interchangeable

The blind answer assigns R07, R10 and R04 to L03, L09 and L18. Keeping the other 15 pairs fixed leaves six arrangements of these three prints. The table gives the top two and the blind choice. `controls.py` prints all six.

| Right prints in L03, L09, L18 order | Subtotal |
|---|---:|
| R04, R07, R10 | 2.871045 |
| R10, R07, R04 | 2.845554 |
| R07, R10, R04 | 2.824942 |

Mirror each right print and align both feet's principal axes while preserving physical scale. Take fourth roots to include lightly loaded toes, smooth and maximize normalized spatial correlation over shifts and rotations of up to 8°. A local best match for each left print yields only 15 distinct right feet. Optimize the total with each right foot used once.

Across the full 18 × 18 matrix the winning sum is 17.497614. Re-solve with each winning edge forbidden in turn. Every other solution omits at least one of these edges, so 17.474907 is the best possible alternative. The margin stays positive for three pressure and smoothing settings (0.022707, 0.024447 and 0.018571).

Pairing by total contact area gives 4/18. Registered linear pressure gives 15/18. Both registered binary shapes and fourth-root pressure recover 18/18. This localizes the useful information to the spatial contact pattern, even with the load magnitudes removed.

## Independent pairs and image scale

The [CAD WALK Healthy Controls Dataset](https://zenodo.org/records/1265420) groups measurements by pseudonymous study record. Take trial 01 on each side of C01 through C18. Match the parent directories in `source.json`. Each record contributes exactly one left and one right capture.

For each 64-bit NIfTI array take the maximum pressure over time at every cell. Orient the toes up and center the result on a 48 × 36 pad. Scale by the foot's maximum to 16-bit grayscale. Each sensor measures 7.62 × 5.08 mm and occupies 9 rows by 6 columns.

The Zenodo license field lists CC BY 4.0. The enclosed `Readme.pdf` links to CC BY-NC-SA 4.0. `NOTICE` and `task.toml` follow the archive notice for these derived pressure maps.

## Blind checks

- **With media.** A fresh GPT-6.3 Astra xhigh agent received only the released question, media and local analysis tools. The model used pose, toe and heel geometry, pressure and a global assignment. It got 15/18 right and cycled the matches for L03, L09 and L18. The valid answer in `blind.json` scores **0**.
- **Question only.** A separate GPT-6.3 Astra xhigh agent received the text of seven questions together, without media, keys or feedback. For this question it chose a guessed permutation (0/18 correct). Its valid answer in `text_only.json` scores **0**.
- **Ordering controls.** All 36 predictions using both directions and every cyclic shift of the listed order score **0**. Uniform odds are 1/18!.

Both agents worked offline by instruction (`web_search = 0`, zero reported network calls). `inputs.json` fixes the prompt and media hashes.

## Reproduce

From the task directory with Python 3.11, NumPy, SciPy and OpenCV, the first command uses only the released assets. The others check the source mapping, controls and verifier.

```sh
python solution/solver.py environment/assets
python authoring/check.py
python authoring/controls.py
python authoring/test_predictions.py
```

This optional check verifies source digests, reconstructs all 36 maps and compares them pixel for pixel.

```sh
python authoring/check.py /path/to/HealthyControls
```
