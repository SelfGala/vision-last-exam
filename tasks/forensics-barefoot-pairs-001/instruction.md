# Can you recognise a walker after a change of pace?

A pressure plate recorded 55 people walking barefoot. We separated each person's six steps and shuffled each set independently. Reunite the six steps of each walker.

In `/workspace/` each ID names one PNG file. Every set contains all 55 walkers exactly once. The numbers 01 through 55 are local to each set.

| Speed rank for this person and foot | Left foot | Right foot |
| --- | --- | --- |
| Slowest | LA01–LA55 | RA01–RA55 |
| Second slowest | LB01–LB55 | RB01–RB55 |
| Fastest | LF01–LF55 | RF01–RF55 |

A separate speed measurement ranked 24 walks for each person and foot. Ties were broken by trial order. These are relative ranks. The six pressure recordings come from separate passes with no shared clock.

Read each sheet from left to right and top to bottom. It contains 44 consecutive frames in four rows of 11. Each frame averages 20 ms on a grid of 44 sensor rows by 32 columns. The toes point roughly up. One sensor occupies three image rows by two columns and measures 7.62 mm by 5.08 mm. Brightness is proportional to pressure within a sheet, with that sheet's highest pressure shown as white. Black includes unloaded sensors and padding after the step. Placement varies and some contacts are partial.

Write `/workspace/answer.json` as one JSON object with exactly the keys `LA01` through `LA55`. Each value must be an array of five strings in the order **LB, LF, RA, RB, RF**. A fictitious entry is `"LA99": ["LB94", "LF98", "RA96", "RB97", "RF95"]`. Use each ID from each set exactly once. All 55 groups must be correct.
