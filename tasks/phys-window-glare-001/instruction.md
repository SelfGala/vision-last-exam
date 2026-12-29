# When two views agree, can the window still be fooling you?

Two photographs through a pane of glass can show the same bright patch even when the brightness is mostly glare. For each pair of spots, decide which one is brighter in a separate reflection-suppressed photograph of the display.

In `/workspace`, folders `pane_A` through `pane_H` show eight displays. Each has two registered sets of grayscale images, `I` and `II`, with different reflections. In each set the filenames end in the analyzer angle in degrees, for example `I_045.png`. The four settings are 0, 45, 90 and 135 degrees. All levels range from 0 to 255.

Each folder has a `meter.json`. In both the images and the file, a location [x, y] is a pixel center with the top left at [0, 0], x increasing rightward and y downward. A spot reading is the arithmetic mean of an 11 by 11 square centered there.

* Each entry in `pools` gives six locations in `centers` and one number in `mean`. That number is the average of their six spot readings in the reflection-suppressed photograph, rounded to two decimal places. Individual readings and the photograph are withheld.
* Each entry in `spots` gives two other locations, A followed by B. Compare their readings in the same withheld photograph.

Use `"T"` for an absolute difference below 6 levels, `"A"` if A is brighter by more than 36 levels and `"B"` if B is brighter by more than 36 levels. There are no intermediate cases.

Write one JSON object to `/workspace/answer.json` with every comparison ID from `Q001` through `Q310` as a key exactly once, no other keys, and one of the three strings as each value. Reward is 1 if all 310 comparisons are correct and 0 otherwise.
