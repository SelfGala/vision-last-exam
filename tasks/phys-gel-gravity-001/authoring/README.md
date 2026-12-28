# Identifying a falling laboratory from the shape of a drop

## Why the camera setup matters

Gravity favors spreading. A gel also has a yield stress, so even a ground run can leave a tall dome. The [experiment](https://arxiv.org/abs/2507.04379) changes formulation as well as gravity. The question supplies one flight and one ground exposure per recipe, each pair taken with the same optics.

Separate the reflective plates, then use the apparent nozzle width above the drop to split the remaining views. This gives groups of two, four and four. Estimate the background in each column above the drop, omit the central nozzle and the substrate reflection, then divide silhouette height by span. Assign the higher half of each group to flight.

| Setup | Highest ground ratio | Lowest flight ratio | Gap at threshold 24 |
|---|---:|---:|---:|
| Narrow nozzle | P06 · 0.19101 | P10 · 0.20765 | 0.01664 |
| Wide nozzle | P01 · 0.26977 | P08 · 0.28977 | 0.02001 |
| Reflective plate | P05 · 0.27753 | P02 · 0.37264 | 0.09511 |

P01 ranks above P10 across setups despite being on the ground. A single pooled split gets 6/10. Within each group the split is unique at four contrast thresholds (21, 24, 27 and 30), even when the lower cut moves from −4 to +4 pixels. The smallest gap over all 36 settings exceeds 0.0127.

As a physical cross-check, `profiles.py` reads the experiment rows in the authors' `vipdrop2-carbopol.h5`. Group by formulation and length setting. In all 17 groups containing both gravity conditions, `height / (rmin + rmax)` is larger in free fall. One unpaired row is omitted. This checks the direction of the effect. The ten image labels come directly from run metadata.

## Reproduce the labeled observations

[VIP-DROP2](https://zenodo.org/records/15806543) supplies a JSON record for each MKV. For L0, Q1, the five recipes are c1, c2, c4, c5 and c6. `g = 0` means flight and `g = 1` means ground. The recording names encode the same field. `source.json` retains the full records, checksums, rotation flags, frame hashes and Matroska cluster offsets.

Take the first decoded picture in the first complete cluster at or after the file's byte midpoint. Rotate to put the plate below the gel. Use the needle and substrate to locate the crop, keep the aspect ratio and normalize by one background gain. None of these operations needs the gravity field.

## Blind checks

- **With media.** A fresh GPT-6.3 Astra xhigh agent received only the released question, media and local analysis tools. The model recognized setup differences and inspected height, edge slope and nozzle penetration. It got 6/10 right, reversing two decisions within each of the two four-image groups. The valid answer in `blind.json` scores **0**.
- **Question only.** A separate GPT-6.3 Astra xhigh agent received the text of seven questions together, without media, keys or feedback. For this question it chose a balanced guess (4/10 correct). Its valid answer in `text_only.json` scores **0**.
- **Ordering controls.** All 12 predictions using cyclic blocks and alternating labels score **0**. There are 252 balanced labelings, or 72 after grouping by optics.

Both agents worked offline by instruction (`web_search = 0`, zero reported network calls). `inputs.json` fixes the prompt and media hashes.

## Reproduce

From the task directory with Python 3.11, NumPy, SciPy and OpenCV, the first command uses only the released assets. The others check the source mapping, controls and verifier.

```sh
python solution/solver.py environment/assets
python authoring/check.py
python authoring/controls.py
python authoring/test_predictions.py
```

The first command needs just `metadata.tar.gz`. The second uses h5py to check the 17 matched experiment settings. The last one uses FFmpeg, the metadata and P01's MKV to reconstruct the selected photograph. Omit P01 for all ten.

```sh
python authoring/rebuild.py /path/to/archive --metadata-only
python authoring/profiles.py /path/to/vipdrop2-carbopol.h5
python authoring/rebuild.py /path/to/archive P01
```
