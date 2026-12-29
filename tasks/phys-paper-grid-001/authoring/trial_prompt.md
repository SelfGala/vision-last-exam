# Can two partial views locate the invisible ink on a bending sheet?

A sheet of white paper carries a fluorescent grid. Under ordinary light you can see a black rectangle and small ticks along its rim. Camera A sees the left part of the sheet from above. Camera B sees the right part from below, upside down relative to A. Their fields overlap, but neither image contains the whole rectangle. Where are the hidden ink crossings in three dimensions?

In `/workspace/`, each query Q01 through Q20 has a synchronized pair of photographs named `Q##_A.png` and `Q##_B.png`. The grid has 13 rows numbered 0 through 12 from top to bottom and 15 columns numbered 0 through 14 from left to right in A's orientation. The outside grid lines follow the printed rectangle. The ticks indicate row and column positions. The print and ink may differ slightly in registration. The sheet bends and twists smoothly while distances along its surface stay nearly constant.

The pair `reference_A.png` and `reference_B.png` shows the same paper in a calibration pose. In `calibration.json`, `reference_xyz[r][c]` gives the measured position of each crossing in that pose. The 3 by 4 projection matrices A and B apply directly to the supplied images. Multiply [X,Y,Z,1] as a column by the matrix and divide the first two outputs by the third to get (column,row) from (0,0) at the upper left. Images are undistorted. Use the same fixed world coordinates in millimeters throughout.

For every query locate the nine intersections formed by rows 3, 6, 9 and columns 3, 7, 11. Write one JSON object to `/workspace/answer.json` with exactly 180 keys of the form `Q##_r{row}_c{column}`, with two digits for the query and no padding on row or column numbers. Each value must be a list of three finite numbers [X,Y,Z] in millimeters, each from −2000 through 2000 inclusive.

The Euclidean position error must be at most 5.0 mm at every intersection. The root mean square Euclidean error over all 180 intersections must be at most 2.0 mm. Both limits are inclusive. Both must be met for credit.
