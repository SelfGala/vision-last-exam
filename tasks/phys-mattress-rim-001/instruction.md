# Can you tell 60 sleepers apart from the two edges of a mattress?

Sixty volunteers each tried the same 28 lying positions. In each position a volunteer settled, shifted slightly, then shifted again. Two pressure mats recorded the same three states. The upper mat was just under the volunteer. The other mat was underneath the mattress. Only its two long sides are visible.

For each position, match the 60 upper records to the 60 lower records. The volunteer in a given slot on the upper sheets stays the same across all positions. The lower records were shuffled independently for every position.

In `/workspace`, `U01.png` and `D01.png` are the upper and lower sheets for one position, and so on through `U28.png` and `D28.png`. Each sheet contains 6 rows of 10 tiles without gaps. Number the tiles 01 through 60 in reading order. Each tile contains three maps side by side in time order, viewed from above with the head end at the top.

* Each upper map has 64 rows and 27 columns. Read the 16-bit grayscale PNG and divide by 500.
* Each lower map has 12 rows and 6 columns. Only the first and last columns are readings. Divide their 8-bit levels by 10 and add 475. Ignore the four zero-filled columns.

Each reading is the mean of a short synchronized burst rounded to a tenth. Higher readings mean more pressure. The two mats span approximately the same area but have different responses and may be slightly offset.

Write one JSON object to `/workspace/answer.json`. For each upper tile `Upp_nn`, give the corresponding lower tile ID `Dpp_mm` as a string. Here `pp` is the two-digit position number on both sheets, and `nn` and `mm` are two-digit tile numbers. Use all 1,680 keys and all 1,680 values exactly once. Reward is 1 for a completely correct pairing and 0 otherwise.
