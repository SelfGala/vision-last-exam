# Which cutting edge came back around?

A four-flute end mill can look almost unchanged after a quarter turn. An inspection station has kept the angle labels for a sparse set of reference photographs. For each of the other groups, determine the **absolute angle of its first view** in the same register. A different flute facing the camera counts as a different setting.

The eight cutters A through H are distinct 8 mm, four-flute end mills. Each has its own zero. The PNGs are silhouette masks measured from side photographs, with the source's fixed tilt correction for that cutter and one common crop. All images of a given cutter share the same camera and pixel coordinates.

In /workspace/indexes.json, each cutter has three entries.

- slots is the number N of distinct nominal angular positions in one revolution. Position j has register 360 j / N degrees for j from 0 through N−1.
- calibration maps file paths to the reference angles in degrees, rounded to 0.01°.
- groups maps each query ID to five file paths in order. From one view to the next, advance by **25 positions** in the positive direction, wrapping modulo N. The first position is unknown. All paths are relative to /workspace.

Use the recorded angular register. The images in a group are sampled stills from one revolution. No physical velocity or exact camera time is needed.

Write /workspace/answer.json as one JSON object with exactly the 128 query IDs from the groups as keys. Each value must be a number in degrees in [0, 360). Use each cutter's own calibration. To pass, the shortest circular error must be at most 3° on every group.
