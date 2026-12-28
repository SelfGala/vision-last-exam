# Through a shop window, which patch really is brighter?

Glare can hide contrast or create contrast that is absent behind the glass. For each pair of spots, decide what a separate reflection-suppressed photograph of the display would show.

In /workspace, pane_P through pane_V contain seven different displays. In each directory, 000.png, 045.png, 090.png and 135.png are four registered grayscale images through the glass at the indicated analyzer angles in degrees. The files contain display levels from 0 to 255. The reference photograph is withheld.

In each meter.json, reference_grid gives sparse readings [x, y, value] from that scene's reference photograph. The spots field gives two other locations [[xA, yA], [xB, yB]] for each comparison. In all files (0,0) is the top left pixel center, x increases rightward and y downward. A reading is the arithmetic mean over the 11 by 11 square centered on a specified pixel.

Use "T" if the two reference readings differ by less than 6 levels. Use "A" if A is brighter than B by more than 36 levels or "B" if B is brighter than A by more than 36 levels. There are no intermediate cases.

Write /workspace/answer.json as one JSON object. Use all 116 comparison IDs as keys and strings "A", "B" or "T" as values. Use every ID exactly once and no other keys. Reward is 1 if every comparison is correct and 0 otherwise.
