# Pairing short speech fragments without lip images

## How the reference pairs were made

[USC-TIMIT](https://zenodo.org/records/19422914) session F1 supplies three synchronized recordings. Each contributes three non-overlapping windows. The image and sound IDs were shuffled separately. `windows.json` gives the file hashes, zero-based first frames and sample ranges. A shared container and time window determine each match.

For example, frame 276 in `usctimit_mri_f1_001_005_withaudio.avi` starts V04. The corresponding microphone excerpt S07 begins at `round(276 × 16000 / 23.18) = 190509`. Each video keeps 16 consecutive frames, rows 19–50 and columns 23–50 inclusive. Decode the original audio to 16 kHz mono signed 16-bit PCM, then take 11,044 samples per window. `source_check.py` compares all 144 cropped frames and 99,396 samples with the original streams.

## Why a short fragment is enough to compare

A single mouth shape can occur in several sounds. Instead of naming a sound, ask which *pairs of moments* in two clips look alike. Tongue and palate motion change the shape of the dark airway. Speech has corresponding changes in energy and frequency content.

The solution smooths the 28 × 32 crops and computes log power in 32 bands spanning 220–7700 Hz from 46 ms sound windows. For each pair of image clips, compare all 16 × 16 short temporal neighborhoods. Build the corresponding blocks for sound, then sum normalized block agreements over the 36 unordered pairs. Enumerating all 9! permutations gives a unique maximum of 9.904429. Second place is 9.419009, exchanging V04 and V09. The same source pairing wins under five changes to spectral, spatial or temporal processing.

| Input comparison | Correct pairs |
|---|---:|
| Sound power ordered against video IDs, either direction | 1 or 2 |
| Mean image darkness against log energy | 0 |
| Spatial MRI similarity against an 80–400 Hz dominant-period estimate | 0 |
| Spatial MRI similarity against reversed acoustic feature order | 1 |
| Spatial MRI similarity against log energy | 9 |
| Spatial MRI similarity against band powers | 9 |

All WAV files have the same length. The energy result shows how much structure comes from comparing tongue shapes across clips. The period test uses a simple speech autocorrelation estimate. The whistle experiment in #320 uses a different frequency range and a sustained gliding tone.

The blind answer exchanges `V02 → S03` and `V06 → S04`. Its score of 6.838876 ranks 69th. An earlier pilot with longer clips and known example pairs was solved.

## Blind checks

- **With media.** A fresh GPT-6.3 Astra xhigh agent received only the released question, media and local analysis tools. The model compared tongue gestures with consonants and spectral timing. It got 7/9 pairs and exchanged the sounds for V02 and V06. The valid answer in `blind.json` scores **0**.
- **Question only.** A separate GPT-6.3 Astra xhigh agent received the text of seven questions together, without media, keys or feedback. For this question it chose a permutation avoiding same-number matches (0/9 correct). Its valid answer in `text_only.json` scores **0**.
- **Ordering controls.** All 18 predictions using both directions and every cyclic shift of the listed order score **0**. Uniform odds are 1/9!.

Both agents worked offline by instruction (`web_search = 0`, zero reported network calls). `inputs.json` fixes the prompt and media hashes.

## Reproduce

From the task directory with Python 3.11, NumPy, SciPy and OpenCV, the first command uses only the released assets. The others check the source mapping, controls and verifier.

```sh
python solution/solver.py environment/assets
python authoring/check.py
python authoring/controls.py
python authoring/test_predictions.py
```

The optional source check uses FFmpeg and the three original AVI files listed in `windows.json`.

```sh
python authoring/source_check.py /path/to/USC-TIMIT/MRI/Data/F1/avi_withaudio
```
