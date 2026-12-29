# A collision on the pasta board

## P11 and P13 between frames 98 and 107

[Five reconstructions and the final photograph](release.png) show an oblique piece at frames 86 and 98. By frame 107 a new piece has arrived behind it, turning the first piece nearly horizontal. The first piece ends at P13 and the newcomer at P11. Their final movements overlap, but the source records put P13 at release 9 (frame 74) and P11 at release 12 (frame 102).

## Reading the exposures

The colour channels encode phases 120° apart. Their mean estimates the time average. Differences encode the real and imaginary parts of each of seven temporal frequencies. [controls.py](controls.py) subtracts a ramp between endpoints, reconstructs the low-frequency residual by pseudoinverse and adds the ramp back. In the reconstructed low-frequency sequence, follow the ridged edges, travel direction and moving shadows back from each pin to the candidate releases.

For an inspection sequence run `python authoring/controls.py frames` from the task root. The script writes the reconstructed frames and endpoint pins. The [20 controls](diagnostic.json) rank by mean exposure fraction, peak change, halfway transition or first strong endpoint agreement at five radii. The best result is 7/15 correct ranks.

The two best local rules tie on total accuracy and miss different members of the pair. The table gives assigned release ranks at a radius of 45 pixels.

| Method | P13 at (247, 304) | P11 at (345, 291) | Correct ranks |
|---|---:|---:|---:|
| Mean exposure fraction | 9 | 11 | 7/15 |
| Halfway transition | 8 | 12 | 7/15 |
| Source events | 9 | 12 | 15/15 |

Across all 20 settings, no local rule gets both of these ranks right. To reproduce the individual predictions from the task root, run

```python
import json
from pathlib import Path
from authoring.controls import photos, scores

pins = json.loads(Path("environment/assets/pins.json").read_text())
for name, ranks in scores(*photos(), pins).items():
    print(name, ranks["P13"], ranks["P11"])
```

## Source and replay

[VISTA](https://huggingface.co/datasets/davidegarde/VISTA) supplies 136 photographs, transformation records and the indexed final mask for `34_gnocchi_making`. All 15 newly created pieces are included. The mask value at each pin equals the object ID plus one. The pin is the deepest interior pixel of that instance in the cropped final mask. The [oracle](../solution/compute.py) ranks these IDs by their 15 distinct formation times at the roller.

From the task root run `python authoring/replay.py JPEG_DIR MASK_DIR EVENTS_JSON` with the take's original frame directory, annotation directory and transformation JSON. The script checks the [source hashes](source.json), crop at (0, 622), [registration matrices](stabilization.json), endpoints, seven 16-bit exposures, pins and identities. It requires NumPy, OpenCV and Pillow.

## Blind runs and controls

GPT-6.3 Astra [High](high.json) and [xhigh](visual.json) each recovered **15/15 release ranks** (`reward = 1`). Each received the [instructions](../instruction.md) and released assets in a fresh context with local tools and a no-network instruction. Both runs reconstructed intermediate frames. High flagged the collision in the centre of the board. The xhigh run followed the short changes around P11 and P13.

| Control | Correct release ranks | Reward |
|---|---:|---:|
| [Prompt only](text.json) · Reading piece IDs as release ranks | 3/15 | 0 |
| [Metadata only](sidecar.json) · Sorting pins by their distance down the board | 1/15 | 0 |

From the task root, `python authoring/regrade.py` checks the [input hashes](manifest.json) and replays the four [saved answers](runs.json) through the verifier.
