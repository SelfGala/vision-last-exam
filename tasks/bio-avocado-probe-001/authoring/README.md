# Will the probe fit?

A line can have the right length and still run through flesh. In the 0° view below, the red line looks plausible. At its first endpoint the full CT gives zero clearance.

![Measured projection and distances to the nearest solid along three proposed lines](evidence.png)

## The withheld measurement

[Andriiashen's FOD CT scans](https://doi.org/10.5281/zenodo.6901633) include projections and full-scan tissue labels. I used the first test specimen by ID and its last recorded day, s01_d10. The scanner recorded 1,440 projections. The archive contains every fourth one. The task uses one in fifteen of those 360 views at regular 15° intervals. [source.json](source.json) identifies them.

The published labels distinguish peel, flesh, seed and internal air. Class 4 contains 648,807 voxels, matching the archive's volume table. Reversing the slice axis puts the labels in detector order. The squared Euclidean distance to any other class is stored losslessly in [the verifier atlas](../tests/clearance.npz). Exterior voxels have distance zero. Only the rectangular box containing the fruit needs storage.

A native voxel is 57.023463 µm before fourfold binning. The effective pitch is 0.228093852 mm. At the released scale a surface can straddle two adjacent samples. The two-voxel radial allowance is 0.45619 mm. A two-voxel shift at each end can move the length by up to four grid steps, or 0.91238 mm. The score uses these fixed bounds on the measured CT grid. The spacing between consecutive line samples at the optimum is 0.03551 mm.

## Finding the optimum

There are 45,149 eligible endpoints with at least 1 mm clearance. [certify.py](certify.py) searches the original integer grid, retaining ties. The only maximizing pair, up to order, is **(272, 235, 357) and (240, 290, 309)**. Its squared distance is 6,353 grid units squared, its length is **18.18038 mm**, and the minimum interpolated clearance is 1.02322 mm.

Three bounds make the search manageable. A feasible sample has at least one cell corner of clearance at least the radius R. The corner-to-corner distance is at most √3 grid steps and distance to a fixed set is 1-Lipschitz, so all corners have clearance at least R − √3 in grid units. Adjacent samples move by less than one cell per axis, even across the whole grid. The two endpoints must therefore lie in one 26-connected component at this lower threshold. A preliminary coarse search gives a lower bound on length. The final pass checks every remaining pair whose distance can meet that bound, testing midpoints first and stopping on a failed sample.

## Evidence in the 24 views

The low-density region near the bottom of the fruit moves across the detector with angle. The projected rind marks the boundary to the exterior. [solver.py](../solution/solver.py) applies a smoothed ramp filter, projects each voxel into every detector and builds a three-dimensional field over the full detector grid at two-voxel spacing. Every low-attenuation component inside the rind remains eligible. It estimates the rind, separates low-attenuation regions inside it and measures distance to their boundaries. Searching for a full straight run with enough radius at all 513 positions recovers a line 18.339 mm long with 0.872 mm minimum clearance.

The material calibration uses a different fruit, Training/s08_d06. Applying the same reconstruction to 24 angles gives a median 0.005673 per voxel for flesh and seed. On neighbouring samples of internal air and soft material, the median of their midpoint intensities is 0.004996. These measurements set the scale in the prompt.

[controls.py](controls.py) compares the main axis of the largest eroded component against a search over feasible straight lines. With five attenuation cutoffs and both parallel and cone projections, the main-axis heuristic passes 0/10. The line search passes 4/10, at 0.00476 and 0.00500 in both geometries. Accounting for the bend in the pocket matters more here than cone correction. [All candidate lines and scores](diagnostic.json) are included.

## Blind evaluation

GPT-6.3 Astra High had the prompt, images and local code tools in a fresh context with web search disabled by instruction. Its [answer](visual.json) was 18.801 mm long, within the length tolerance. It failed the clearance test at 30 of 513 positions, including the first endpoint. These samples evaluate one physical span. A camera-only control using a centred 80-step vertical line also passes the length test but misses internal air at every position.

## Reproduction

From the task directory with NumPy, SciPy and OpenCV installed, run the following. The first command expects the directory containing the extracted Avocado folder. The remaining checks use files in this package.

    python authoring/replay.py /path/to/extracted/archive
    python authoring/certify.py
    python authoring/controls.py
    python authoring/evidence.py

The image solver reads the workspace alone. The certificate, overlay and grading routines use the withheld atlas.

## Trial records

[Run records](runs.json) include the tool-enabled visual answer, a prompt-only answer, the file metadata control and the image-only reference. [Input hashes](input_hashes.json) identify the exact images. Run `python authoring/regrade.py` from the task directory to verify the files and score the four answers.
