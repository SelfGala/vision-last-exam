# Robot command recovery through a fixture opening

## Independent reference

[Simonič and Majcen Horvat](https://doi.org/10.5281/zenodo.6364950) recorded the results of copper ring insertion attempts made by a Franka Emika Panda. Each attempt has a camera image and matching robot and sensor recordings. The target is a nominal displacement in the robot frame. The measured position under load can differ from the command.

The release uses slots 1 and 3. Each has one example from every command class. Trials were screened to find a recoverable pair of runs. In each slot and command directory we used the second photograph in chronological order. The mapping in `source.json` lists the source names, SHA-256 digests, reference rows and reference positions. The visible patch uses rows 146 through 221 and columns 80 through 159, zero-based, from the original decoded color image. There is no resizing, per-image rescaling or simulated displacement.

The directory name supplies the nominal label. A second check uses only the three reference coordinates at the first minimum of commanded Z in the paired `x_ref_` log. The componentwise median X and Y within the complete balanced series gives the nominal center. Subtract that center and round the residuals in millimeters. Both sets of thirteen labels are recovered exactly. Using the aligned trial instead of the median changes the unrounded values only slightly. Relative to the aligned trial the largest discrepancy from an integer command component is 0.10 mm.

## Recovery from the released images

The copper and metal boundaries and the distribution of reflected light inside the opening respond to contact. The surrounding static material and the angle to each slot can dominate raw pixel comparisons. Subtract the mean image of each separate run. Remove each residual vector's scalar mean, normalize its length and compare by squared Euclidean distance. These steps emphasize changes inside the opening relative to that slot's typical appearance.

The nearest individual reference is correct for only seven queries. Each of the thirteen settings is used once, so minimize the total cost over bijections. To find the next best total, forbid each chosen edge separately and solve again. Every other permutation excludes at least one such edge. The lowest two costs on the release are 6.646211722 and 6.648627440. The second permutes Shot01 and Shot02. The margin is small. Changing any of the four labels missed by the blind agent raises the optimum by at least 0.047. A uniform permutation succeeds once in 13! possibilities.

With the supplied RGB information, removing 3, 5, 8 or 10 columns at both sides still gives the correct answer. Using grayscale without cropping also succeeds. Combining grayscale with a five-column trim exchanges Shot01 and Shot02. This example depends on the imaging conditions and available color or spatial information. It is not a general calibration procedure for unseen fixtures.

## Trial and checks

An earlier version with a wider field of view was solved using the gripper. This version removes that view and uses a different test selection and permutation. It was tested once with a fresh GPT-6.3 Astra xhigh agent that had only the final prompt, images and local tools. It reported zero searches and network calls. Windows had no separate network namespace. The agent compared displacements, tilt, edges and highlights. Shot08 and Shot12 were exchanged, as were Shot09 and Shot11. It identified these four as uncertain. Its valid prediction in `blind.json` scores 0.

Run `python authoring/check.py` from this directory to verify the SHA-256 manifest, command labels and solver sensitivity. Append the local path to the source `insertion-dataset.zip` to reproduce every released crop and reference row. All verifier inputs and solution inputs are already local.
