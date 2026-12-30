# An inspection outside the scan window

A surface wave passes the detector, reaches the damaged region and returns. At 221.88 µs the changed signal is strongest at the lower right of the window. Its direction narrows the search. Its phase at different frequencies supplies the range.

![Direct pulse, registered return, estimated focus and inspection distances](evidence.png)

Tiles in the figure are zero-indexed. The two small panels use separate display gains. The reconstruction uses the original common scale.

## The experiment

[Open Guided Waves](https://doi.org/10.5281/zenodo.5105861) released full scanning laser Doppler measurements of an omega-stiffened CFRP panel. The [experiment description, section 2.1](https://pmc.ncbi.nlm.nih.gov/articles/PMC8987639/) puts the first 15.3 J impact at x = 0.38 m and y = 0.33 m. That reported strike coordinate defines the target. A different second blow enlarged the damage. The comparison here ends before that blow.

The original records cover a 483 by 483 grid at 1 mm spacing. Both inputs contain only the central 125 by 125 window of that scan, from 188 to 312 mm inclusive on both axes. Each uses the first 448 samples of the 100 kHz five-cycle experiment. The velocity increment is 1/256000 m/s. The impact lies about 153 mm from the source and 70 mm beyond the nearest corner of the released window.

The study used a hemispherical projectile of radius 25 mm. The task uses that length to define an inspection footprint 50 mm across. The inspector needs to cover the reported strike. The footprint does not describe the extent of the delamination. Any point in the specified tolerance disk is valid. A uniformly random centre on the panel passes with probability 0.79%.

## Recovering range as well as direction

1. Register the first 96 frames of the two surveys. For each 36-frame interval allow the repeated field to change in gain and by small offsets in time and position. Subtract the resulting fit. The integer shift of A is one row up and three columns left.
2. In the first 114 frames of A, fit a propagation phase slope from radial samples 24–57 mm from the centre. Short separations resolve phase wraps on longer ones. Retain the angular dependence and frequency dependence of these measured slopes.
3. For each proposed scatterer, add the outward and return path phases and the burst-centre delay. Combine the changed field coherently over 75–127.5 kHz, using a tapered time gate starting at frame 192. Smooth by a carrier wavelength and centre the connected half-height region containing the strongest focus outside the window.

The [image-only reconstruction](../solution/solver.py) puts the head at (398.84, 341.95) mm, 22.31 mm from the reported impact. A return from distributed damage can be displaced from the initial strike. Moving the gate start to 160 or 224 gives distances of 22.31 and 22.52 mm. Retaining frequency-dependent phase but averaging the directions also passes at 23.90 mm.

The direct field at 100 kHz gives a median wave number of 0.57525 radians/mm, or a wavelength of 10.92 mm. [Nine combinations](stability.json) of smoothing width (0.75, 1, 1.25 wavelengths) and relative contour height (40, 50, 60%) produce one connected focus each. Their errors span 21.92–24.26 mm. This measures the stability of the chosen region. Its offset from the strike is much larger than the 1 mm scan pitch.

## What simpler rules recover

[The control file](diagnostic.json) includes six wave speeds and two gate starts for an envelope travel-time search. All twelve use the same registered residual. The closest misses by 55.3 mm. Focusing the raw difference gives 41.1 mm. The post-impact survey alone gives 165.7 mm.

[The blind answer](visual.json) was (404, 340) mm. The model found the correct side, but its centre was 26 mm from the impact, one scan pitch beyond the 25 mm limit. The binary score is 0. The two centres in panel D show the size of that miss.

## Reproduction

From the task root, use the two unmodified archives named in [source.json](source.json). Extract them into a common directory. The replay checks the coordinate and timing files, the SHA-256 of each original velocity-file prefix through sample 447, and all 14,000,000 supplied velocities after quantization.

```sh
python authoring/replay.py /path/to/extracted
python authoring/controls.py
python authoring/stability.py
python authoring/evidence.py
```

The last three commands need only the task package. The impact coordinate enters the diagnostics after reconstruction.

## Trial records

The blind trial read “The laser only scanned the central window supplied here.” The current version states “You see only the central window of the laser scan.” The latter describes the crop accurately. The two image sequences, coordinates and score are unchanged.

[Run records](runs.json) include the tool-enabled visual answer, a prompt-only answer, the file metadata control and the image-only reference. [Input hashes](input_hashes.json) identify the exact images. Run `python authoring/regrade.py` from the task directory to verify the files and score the four answers.
