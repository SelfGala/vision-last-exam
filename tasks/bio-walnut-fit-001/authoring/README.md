# Which way does a loose walnut half go back in?

## Why five shells change together

Look at [S31](../environment/assets/shells/S31.png). With [K52](../environment/assets/pieces/K52.png) already in place, [K82](../environment/assets/pieces/K82.png) fits better than [K61](../environment/assets/pieces/K61.png) on both the collision and radial terms. Yet [S01](../environment/assets/shells/S01.png) needs K82. Following that displacement through the other shells changes five pairs.

| Shell | Minimum total collision | Minimum joint cost |
| --- | --- | --- |
| S31 | K52 + K82 | K52 + K61 |
| S01 | K54 + K66 | K66 + K82 |
| S24 | K19 + K72 | K54 + K72 |
| S03 | K32 + K35 | K19 + K32 |
| S23 | K57 + K61 | K35 + K57 |

Across these five shells the collision cost increases from 22.44 to 29.20, but the radial mismatch drops from 1,195.65 to 339.90. After scaling each term by its median over all candidate triples, the total falls from **1.590 to 1.109**. The [diagnostic](diagnostic.json) lists the pairs and component sums.

## From the images to an assembly

Each [kernel image](../environment/assets/pieces/K52.png) has three registered sections. Look for a common supporting line along the exposed cut at all three heights. The [solver](../solution/compute.py) interpolates threshold crossings and measures straight boundary support near that line. It puts the kerf midpoint 2 px beyond the cut edge.

For each shell and pair, try both faces of each piece. Turning a piece over flips each panel vertically and exchanges the two outer panels. The two inward normals must point in opposite directions and the signed offsets of the cut plane must be opposite. Each half can slide along the plane. A 3° search minimizes intersection with walls, partitions and the exterior across the three sections on a 0.4 mm grid.

Now check the fit against [profiles.png](../environment/assets/profiles.png). It records the intact tissue summed over all three heights at each radius from the shell centre. The radial sum removes the absolute rotation angle and the section order. It still constrains which pieces can share the observed distribution of material at a given offset. Compare the reassembled wall and both halves to that row by mean squared error. Divide each cost by its median across the 146,412 proposed triples, add the two terms and select one pair per shell with every piece used once.

## What is identifiable

| Decision rule | Result |
| --- | ---: |
| Best shell per piece | 20/84 shell IDs |
| Two slots per shell, no shared cut | 65/84 shell IDs |
| Best pair per shell, ignoring reuse | 39/42 pairs |
| Global cover by collisions alone | 79/84 placements |
| Global cover by radial mismatch at the fitted poses | 82/84 placements |
| Global cover by both terms | 84/84 placements |

The two single-term covers fail differently. Collision alone displaces five pieces. Scoring the geometric poses by the radial term alone exchanges K61 and K83. Halving the radial weight changes six assignments (78/84). Equal and double weights both give 84/84.

The [certificate](diagnostic.json) assigns a price to each shell and each half. For every selected triple the three prices sum to its joint cost. All unused triples cost at least 0.0201 more than their price sums at equal weight. Any other complete cover uses all the same prices and at least one unused triple, so it costs strictly more. The equal and double weight certificates share the same cover and interpolate over that entire interval.

For each selected triple, [diagnostic.py](diagnostic.py) also checks every sampled orientation, cut offset and face after minimizing the slide along the cut. Forcing a wrong face raises the collision cost by at least 2.55. Keeping the correct faces but missing either orientation by more than 10° raises it by at least 5.56. These margins refer to the discrete geometric search.

The shortest of the 84 maximum section spans is 88.14 px on [K55](../environment/assets/pieces/K55.png). Moving each end by one pixel gives an angular scale of about 1.30°. The half-step of the angular search is 1.5°. The original 10° tolerance also accommodates differences between CT acquisitions and uncertainty in the cut direction. The largest observed angular error is 3.902°.

## Source records

All 42 walnuts in the [CWI collection](https://doi.org/10.1038/s41597-019-0235-y) are used. The six Zenodo records and CC BY 4.0 attribution are in [NOTICE](../NOTICE). [source.json](source.json) gives the recorded specimen IDs, hashes for all 252 source slices and the display transforms. The shell identity comes from the specimen ID. Face and angle come from inverting the recorded transform for each piece.

Use FDK positions 1 and 3 at indices 200, 250 and 300, spaced 5 mm apart. Position 1 supplies the wall and the radial record of the intact foreground. Position 3 supplies the kernel. Choose a plane that crosses little tissue while keeping the halves roughly balanced. Omit a strip about 0.8 mm across. Centre each half independently, apply the recorded turnover and spin, and shuffle the IDs. The grayscale triptychs retain measured attenuation at 0.2 mm per pixel. The [source check](reconcile.py) rebuilds the images, profiles and labels from the original files.

## Blind evaluation

Two fresh Codex CLI sessions ran GPT-6.3 Astra on the same [inputs](manifest.json), once at each effort level. Each session had local Python and image tools. Windows MXC blocked outbound access for commands and their child processes (`sandbox_workspace_write.network_access=false`). Web search and escalation were disabled. Before reading the inputs, each session ran a Python TCP probe and received `WSAEACCES` (10013).

| Effort and raw answer | Placements | Complete walnuts | Maximum error | RMS error | Reward |
| --- | ---: | ---: | ---: | ---: | ---: |
| [High](high.json) | 84/84 | 42/42 | 2.62° (K71) | 0.80° | 1 |
| [xhigh](visual.json) | 84/84 | 42/42 | 2.67° (K53) | 0.66° | 1 |

Both runs recovered all shell IDs and turnover flags. Both used the radial totals, cut geometry and CT partitions. The xhigh run checked other sections where S26 and S31 showed local overlap. Both recovered the five pairs in the opening example. RMS summarizes the angular errors. The verifier applies the 10° limit to each half.

The [run records](runs.json) include command settings, isolation probes, input and answer hashes, timing and tool counts. The [frozen record](frozen.json) identifies the manifest, verifier, labels and [image reconstruction](reconstruction.json) used for both trials. A control using only the ID ranges gets three shell IDs right. Ordering by PNG byte count gets one. Neither places a piece correctly.

[Earlier trials](iterations.json) include a grayscale pilot, the previous submission with aligned cuts and an intermediate free-pose version with a directional column profile. All four earlier runs passed. The column profile preserved information about the direction of the cut, and the additional full reconstruction was unusually smooth on S42. The current radial record uses the same two FDK acquisitions for all specimens. It preserves the original three heights, 42 specimens and 10° gate.

## Reproduction

From the task directory, use Python 3.11 with NumPy, SciPy and OpenCV.

```sh
python authoring/check.py
python authoring/diagnostic.py
python authoring/reconcile.py PATH_TO_SOURCE
```

The first command checks the distributed files, verifier boundaries, saved answers and earlier predictions. The second rebuilds the fits, ablations and certificate from the PNGs before opening the labels to grade them. Only the last command needs the original Walnut1 through Walnut42 directories. It also accepts a parent containing W1/Walnut1 through W42/Walnut42.

For the image-only solution, copy `environment/assets` to an empty directory, set `VLE_WORKSPACE_DIR` to that directory and run `python solution/compute.py`. The script writes `answer.json` in the copy.
