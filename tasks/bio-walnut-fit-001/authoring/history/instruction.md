The kernels of 42 walnuts were each split into two pieces in CT. Can you put all 84 pieces back into the shells they grew in, facing the right way?

The files in `/workspace/shells/` (S01–S42) and `/workspace/pieces/` (K01–K84) are masks measured from real X-ray scans. Each PNG has three square panels. Read them left to right as parallel cross-sections 5 mm apart, in the same order for every file. All have the same scale of 0.2 mm per pixel. White denotes material on a black background. A shell includes its internal partitions. Shell and kernel masks come from different scans of the same intact nuts, so small segmentation discrepancies and natural air gaps are expected.

Each kernel was divided by one plane perpendicular to the sections. A narrow strip about 0.8 mm wide was omitted at the cut. Each piece was turned in its own plane to put the cut on the vertical midline, with the material on the right. Pieces were independently centred vertically. Each shell has its own orientation. A file's three panels always move together. No reflections or changes of scale are needed.

For each piece report the shell it came from and the clockwise angle in degrees needed to rotate the displayed piece back to its orientation in that shell. A right-pointing arrow would point down after a clockwise quarter-turn. Do not report translations. Each shell takes two pieces.

Write only one JSON object to `/workspace/answer.json`. Use every piece ID exactly once. The value is [shell ID, angle] with a number in [0, 360). Example format with fictitious IDs is `{"K99":["S98",103.5]}`. Every shell must be correct and every angle must be within 10 degrees of its recorded value, measured around the circle.
