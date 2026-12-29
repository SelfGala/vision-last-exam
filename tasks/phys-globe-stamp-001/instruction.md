# Where did the mark on the back of the globe go?

Imagine putting an invisible dot on the back of a desk globe. Someone spins the globe, sometimes sliding and turning the stand as well. You have the starting photograph and a shuffled set of snapshots. Where is the dot in each snapshot?

The three folders A, B and C under /workspace show the same printed globe in separate takes. In each folder, the file ending in _start.jpg is the reference photograph. Start a new dot for each take. The other photographs are unordered. Each shows one pose of the globe from the same stationary camera as that take's reference. The globe spins about a tilted axle attached to the stand. The stand can move on the tabletop.

Use right-handed camera coordinates with x right, y down and z away from the camera. At the start of each take, the unit vector from the globe centre to the dot is [0, 0, 1], parallel to the optical axis. The dot stays on the same material point of the printed surface throughout that take. Report the three-dimensional direction from the moving centre to the dot, including when it is hidden. Translating the centre alone leaves the direction unchanged.

/workspace/camera.json gives the original OpenCV intrinsics K and distortion coefficients. For each reference photograph, lower_pole is the approximate unit vector from the centre toward the lower end of the axle and table_up is the upward table normal. The images have been cropped by removing 48 rows at the top and 60 at the bottom. Horizontal coordinates are unchanged.

Write /workspace/answer.json as one UTF-8 JSON object. Use the filename stem of each non-reference photograph exactly once, A01 through A23, B01 through B20 and C01 through C15. Include all 58 keys with no extras or padding. Each value is an array [x, y, z] of three finite numbers with Euclidean length in [0.98, 1.02]. Angles are measured between the normalized prediction and the reference vector. Reward is 1 only when every angular error is at most 5 degrees and the root mean square of the 58 angular errors is at most 4 degrees. Otherwise it is 0.
