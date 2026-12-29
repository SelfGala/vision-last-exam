# Can the way a foot rolls off the ground reunite opposite feet?

A pressure plate recorded 55 barefoot walkers. Left and right records were filed separately. Find the right foot belonging to each left foot. Each walker appears exactly once in each set.

In `/workspace/`, L01–L55 are left feet and R01–R55 are right feet. Each foot has two PNG sheets, A and B, from its first and last recorded trials. Each trial is a separate walk across the plate. The opposite foot was recorded on another pass. There is no shared clock between trials.

Read a sheet as 44 frames in row order, 11 per row. Each frame averages a consecutive 20 ms interval and shows 44 sensor rows by 32 sensor columns. The toes point approximately up. Sensor rows are 7.62 mm apart and columns are 5.08 mm apart. A cell occupies three image rows and two image columns. Each 8-bit intensity is proportional to local pressure on a fixed scale within the sheet. Each walk was normalized separately so its highest pressure is white. Black includes unloaded sensors, spatial padding and frames after the recording. Contacts can be partial, and foot placement and stance duration can change between walks.

Write `/workspace/answer.json` as one JSON object with exactly the keys `L01` through `L55`. Each value must be the corresponding right foot ID, using each of `R01` through `R55` exactly once. Use no extensions or trial suffixes. A fictitious entry is `"L97": "R98"`. All 55 pairs must be correct.
