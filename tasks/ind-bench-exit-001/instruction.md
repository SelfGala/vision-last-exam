# Can the screw slide straight out?

A parts feeder can pull a fastener along its own shaft. The planner reserves a safety corridor for that pull. From overhead photographs, identify every other part whose safety envelope intrudes on each corridor.

## Data and scale

- /workspace/trays/B01.jpg through B53.jpg are photographs of the parts on a wood surface. Each is 1280 by 960, reduced from a 1920 by 1440 sensor. Use sensor pixels throughout. The origin is at the top left corner, x increases right and y increases down. Multiply photograph coordinates by 1.5 to get sensor coordinates.
- /workspace/catalog/K01.png through K13.png show isolated examples at sensor scale, with a small border. For screws and nails the head is on the left and the tip or free threaded end is on the right.
- In /workspace/board.json, anchors gives approximate [x, y] positions of all parts in each tray. Each coordinate was rounded to the nearest 32 sensor pixels to identify the part. Recover its actual centre, axis and family from the photograph. The centre is the centre of the tight oriented rectangle around the entire part, including any covered portion. Part IDs are local to a tray. Ignore shadows.
- gauges gives the nominal [length, width] for each catalog family. Use these dimensions even if an individual part looks slightly larger or smaller. moves gives [tray, moving part, end leading] for each test.

## Clearance rule

For a part of length L and width W, place a line segment of length L minus W along its shaft, centred on the recovered centre. The closed region within W/2 of the segment is its safety envelope. Equal dimensions give a disk.

Start each test from the original photograph. Translate the moving part along its axis without rotating, indefinitely in the direction of the indicated end. Keep all other parts fixed. List every other part whose envelope touches or overlaps the moving envelope at any point. Include initial overlaps and continue the sweep past all contacts. Use the projected plane even where one part lies on another. The tray edge has no effect.

The tests have a clearance margin. A centre error up to 6 sensor pixels in Euclidean distance and an axis error up to 1.5 degrees for L at least 500, 3 degrees for 200 < L < 500 or 6 degrees for shorter parts preserve the reference decisions for the correct families and head directions.

## Output

Write /workspace/answer.json as a single UTF-8 JSON object containing M001 through M363 exactly once with no extra or padded keys. Each value is the array of other part IDs in ascending string order with no repetitions. Use an empty array for a clear pull. Reward is 1 only if every array matches exactly, otherwise 0.
