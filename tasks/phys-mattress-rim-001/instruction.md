# Can the edges of a mattress tell how someone shifted in bed?

A volunteer lies down, adjusts their position slightly and shifts again. A fine pressure mat above the mattress records the three states. A second mat underneath records the load after it has spread through the mattress. Only the outermost ring of sensors on that mat is available. Pair the two records of each movement.

There are 60 independent sessions. The upper sheet U and the lower sheet D with the same two-digit session number belong to the same volunteer. Each session contains 28 movements. In /workspace, U01.png through U60.png and D01.png through D60.png are grayscale contact sheets. Each sheet contains 7 rows of 4 tiles without gaps. Number the tiles 01 through 28 in reading order. Within a session the order of the upper tiles and the order of the lower tiles were shuffled independently.

Each tile shows three measurements side by side in time order, from left to right. Each measurement is the mean over a short synchronized burst, rounded to a tenth. Larger values mean greater pressure. Both mats span approximately the same area. They are displayed from above, with the head end at the top. There may be small placement differences and the response to a given load depends on sensor location.

* In U each measurement is 64 rows by 27 columns. Read the PNG at full 16-bit depth. Divide by 500 for the instrument reading.
* In D each measurement is 12 rows by 6 columns. Only the perimeter is measured here. Ignore the zero interior. Divide the other 8-bit pixel values by 10 and add 475 for the instrument reading. The two instruments have different scales and offsets.

Write /workspace/answer.json as one JSON object. For each upper tile use a key Uss_nn and give the corresponding lower tile as the string Dss_mm, where ss is the same session number and nn and mm are tile numbers. Always use two digits for each number. Use all 1,680 keys and all 1,680 values exactly once. Reward is 1 for a completely correct pairing and 0 otherwise.
