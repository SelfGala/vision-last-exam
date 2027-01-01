# Which way does a loose walnut half go back in?

The edible kernels of 42 real walnuts were digitally split in two. All 84 loose halves have been mixed up, spun independently and sometimes turned over. Find the two halves that grew in each shell and restore their orientation.

Each PNG in `/workspace/shells/` (S01–S42) and `/workspace/pieces/` (K01–K84) shows three parallel X-ray CT sections of one object, 5 mm apart. The panels are registered, with 0.2 mm per pixel. Brighter pixels show greater attenuation. Shell images retain the walls and internal partitions. Piece images retain kernel tissue from a separate acquisition of the same walnuts. Expect natural air gaps and small differences between scans.

One more image records how much material lay at each radius before the split. `/workspace/profiles.png` is a 16-bit grayscale image, one row per shell in order S01–S42. Each row combines **all three** intact sections from the shell scan. There is no direction or panel order in this measurement.

For each intact panel, measure radius in pixels from its central pixel (125, 125) with zero-based indices. Distribute each grayscale value linearly between the two nearest integer radii, putting it entirely in one bin for an integer radius. Add across the three panels, divide by 16 and round to the nearest integer. The columns represent radii 0 through 178. The intact panels use the same intensity scale as the triptychs. Expect an approximate fit because of the different scans and the tissue lost in cutting.

Each split was one plane perpendicular to the sections. A strip about 0.8 mm wide was removed along that plane. The halves were centered separately. The location and direction of the cut are unknown. The three panels of a file always move together.

For each piece, give its shell ID, a turnover flag and a clockwise angle in degrees. Apply the operations in this order.

1. For flag 1, turn the piece over about a horizontal axis. Exchange the left and right panels and flip **each** panel top to bottom. For 0, leave all panels as shown.
2. Rotate each panel clockwise by the given angle. A right-pointing arrow would point down after a clockwise quarter-turn.
3. Allow one common translation of the three panels into the shell. Do not report this translation.

Write one JSON object to `/workspace/answer.json`. Every piece ID must occur exactly once. Its value must be `[shell ID, flag, angle]` with a numeric flag of 0 or 1 and a finite angle in [0, 360). For example, `{"K99":["S98",1,103.5]}` uses fictitious IDs. Each shell takes two pieces. Score 1 requires all 84 shell IDs and flags to be correct and every circular angle error to be at most 10°. Otherwise the score is 0.
