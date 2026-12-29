# Which inspection card belongs to this cutting edge?

The labels came off 74 microscope photographs of worn turning inserts. Each tray still has its own set of inspection cards. Reunite every photograph with the correct card, using each card once within its tray.

The same CNMG insert design is seen from the flank in every photograph. Inspect the upper right corner. The cutting edge runs approximately horizontally. The wear land can be a dark scraped region as well as bright metal. The inspector excluded the rounded 0.4 mm nose. A bright bevel or a long narrow chip need not correspond to a large wear area.

In /workspace/trays.json each card lists two integer readings, in this order.
- Maximum flank wear width (VBmax) in hundredths of a millimetre, perpendicular to the cutting edge.
- Projected wear land area in hundredths of a square millimetre.

The specimens table gives the approximate scale in pixels per millimetre for every file in /workspace/specimens. The examples table lists [scale, width, area] for eight other inserts. /workspace/examples contains those photographs and aligned trace images showing the microscope operator's measurement strokes in green. Use these to locate the working edge, distinguish the wear boundary from glare and estimate the two readings jointly. A tray's cards differ pairwise by at least 0.20 mm in width or 0.17 square millimetres in area, or both.

Write /workspace/answer.json as one UTF-8 JSON object with every one of the 74 specimen IDs exactly once. No extra keys or whitespace inside key names. The value is the matching card ID as a string from the same tray. Use IDs without file extensions. Reward is 1 for the exact one-to-one assignment across all trays and 0 otherwise.
