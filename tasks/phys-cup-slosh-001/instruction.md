A robot carried an open cup of water along 15 paths. Can you tell which trip you are looking at from one second of the water surface?

The camera rode with the cup. Each file in `/workspace/cup/` shows one trip. The 24 panels in a PNG are consecutive frames in reading order, six per row, at 24000/1001 fps. White is the observed liquid silhouette. Only the segmented liquid region is shown. These are side views, so the front and back of a wave can overlap.

The cylindrical cup stayed upright with a fixed orientation. Its inner radius is 50 mm and the water depth at rest is 70 mm. Each panel is 258 columns by 256 rows. The resting level is halfway down the panel. The vertical scale is about 2.8 pixels/mm. The central 89% of the width of the cup is shown. The robot's positive y direction points right in the image and positive z is up. The cup starts each trip at rest.

Each CSV in `/workspace/motion/` is a different commanded motion, with time from the start of the trip in seconds and x, y, z accelerations in m/s². Some trips follow exactly the same horizontal motion. The start of each excerpt is unknown. Match the excerpts to the motion files, using each file once.

Write one JSON object to `/workspace/answer.json` with all 15 cup IDs as keys and the matching motion IDs as values, omitting file extensions. A fictitious entry is `{"C99":"M98"}`. All matches must be correct.
