# Can you tell which way the robot missed through the inspection hole?

A robot inserts a small copper ring into a fixture. The only view available is through a small round inspection opening in the front of the fixture. Using one 80 by 76 image per attempt, diagnose the programmed horizontal targeting error. A technician wants to know both the axis and the amount of the offset.

The 13 labeled `Ref_*.png` images are a calibration run at one slot. Each filename gives the commanded setting. The 13 unlabeled `Shot01.png` through `Shot13.png` come from a different slot on the same fixture. The robot, gripper and camera orientation are shared. The framing and appearance of the surrounding fixture can change. Every photograph is from a different attempt. Each view uses the same unscaled pixel crop and its original colors. The motion above the fixture is hidden.

In each run, each of these settings occurs exactly once.

- `aligned` means zero programmed error.
- `X+1`, `X+2`, `X+3`, `X-1`, `X-2`, `X-3` are the signed X offsets in millimeters, with Y unchanged.
- `Y+1`, `Y+2`, `Y+3`, `Y-1`, `Y-2`, `Y-3` are the signed Y offsets in millimeters, with X unchanged.

The axes and signs are those of the robot, as demonstrated in the calibration images. Report the programmed setting. The actual tool can deflect under contact, so the achieved position or a suggested correction is a different quantity.

Use only the supplied material. Write a single JSON object to `/workspace/answer.json`. Use exactly the keys `Shot01` through `Shot13` without extensions and the 13 case-sensitive label strings above as values, each once. The reward is 1 for all 13 settings correct and 0 otherwise.
