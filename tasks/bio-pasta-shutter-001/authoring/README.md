# A collision on the pasta board

## The collision that reveals the order

[Five reconstructions and the finish](release.png) show the central part of the board. At t = 86 and 98 an oblique piece sits in front of the upper cluster. At t = 107 a new piece has arrived behind it. The earlier piece turns nearly horizontal and ends at P13. The arrival ends at P11. Assigning both to the latest strong change would lose the frame-74 release. The source links P13 to release 9 and P11 to release 12 at frame 102.

## Reading the exposures

The colour channels encode phases 120° apart. Their mean estimates the time average. Differences encode the real and imaginary parts of each of seven temporal frequencies. [controls.py](controls.py) subtracts a ramp between endpoints, reconstructs the low-frequency residual by pseudoinverse and adds the ramp back. The intermediate images are estimates. In the recovered sequence, follow the ridged edges, travel direction and moving shadows back from each pin to the candidate releases.

For an inspection sequence run `python authoring/controls.py frames` from the task root. The script writes the reconstructed frames and endpoint pins. The [20 controls](diagnostic.json) rank by mean exposure fraction, peak change, halfway transition or first strong endpoint agreement at five radii. The best place 7 of 15 pins correctly.

## Source and replay

[VISTA](https://huggingface.co/datasets/davidegarde/VISTA) supplies 136 photographs, transformation records and the indexed final mask for `34_gnocchi_making`. All 15 newly created pieces are included. The mask value at each pin equals the object ID plus one. The pin is the deepest interior pixel of that instance in the cropped final mask. The [oracle](../solution/compute.py) sorts the recorded formation frames. This uses all 15 distinct event times, independently of when the pieces land.

From the task root run `python authoring/replay.py JPEG_DIR MASK_DIR EVENTS_JSON` with the take's original frame directory, annotation directory and transformation JSON. The script checks the [source hashes](source.json), crop at (0, 622), [registration matrices](stabilization.json), endpoints, seven 16-bit exposures, pins and identities. It requires NumPy, OpenCV and Pillow.

## Blind evaluation

One independent GPT-6.3 Astra xhigh trial received the [prompt](../instruction.md) and released assets in a fresh context. Local computation and image inspection were available. Network use was excluded by instruction, with zero web searches.

**15/15 release ranks, reward 1.** Decoded temporal Fourier modes, inspected sparse changes and short pulses in local patches and distinguished the arriving piece at frame 102 from an older piece rotating as it was struck.

A separate prompt-only run scored 0. The [non-image control](sidecar.py) scored 0 (1/15 scored groups). [Run records](runs.json) include the answer hashes and component scores. [Input hashes](manifest.json) identify the exact trial version. The [visual answer](visual.json), [prompt-only answer](text.json) and [non-image answer](sidecar.json) can be regraded with the submitted verifier.

From the task root run `python authoring/regrade.py`. This uses the task's verifier on copies of the saved answers in a temporary workspace.
