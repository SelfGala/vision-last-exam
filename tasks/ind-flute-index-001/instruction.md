# A quarter turn later, is it the same cutting edge?

An inspection camera photographed a four-flute, 8 mm end mill through one revolution. The angle labels are missing from most views. Recover the absolute spindle register of every unlabelled photograph, distinguishing the four physical flutes.

The 399 PNGs in `/workspace/views/` are unsegmented colour crops. Each shows a close-up of metal inside the cutting profile. The camera, lighting and magnification were fixed. The crop centres follow the spindle axis, which leans 1.145° to the right from top to bottom in camera coordinates. The windows keep the original camera orientation. Their heights along the axis vary independently over a span of 160 output pixels, so even neighbouring views can be disjoint. The crop origins were rounded to camera pixels before 4× downsampling. On the near side of the tool, the visible surface moves to the left as the register increases.

In `/workspace/indexes.json`, `calibration` maps seven view IDs to their nominal angles in degrees, and `queries` lists the 392 remaining IDs. Add `.png` to an ID for its filename. The camera sampled every position of one uniform angular register exactly once. Slot j has nominal angle 360 j / 399 degrees for j from 0 through 398. The recorded values are rounded to 0.01°.

Write `/workspace/answer.json` as a single JSON object containing exactly the 392 query IDs as keys. Each value must be a number in degrees in [0, 360). For example, a fictitious entry is `"Q999": 47.2`. The shortest circular error from the recorded angle must be at most 0.91° for every query, about one slot.
