# Can you spot a falling laboratory from a blob of gel?

These ten real side-view shadowgraphs were recorded in a drop-tower experiment. Five show the laboratory in free fall (very low effective gravity). Five are ground reference runs. Work out which is which.

Each run deposits a nominal 0.5 mL of a clear gel through a nozzle onto a pre-coated surface. The pictures show the settled shape after dispensing, with the nozzle still present. This is a yield-stress material. It can support a non-flat shape even on the ground. Five formulations of different stiffness were tested once in each condition. You are not told which runs form pairs. The paired runs have the same apparatus configuration. Camera magnification, lighting and the appearance of the substrate can differ across configurations.

Inspect `/workspace/P01.png` through `/workspace/P10.png`. Each view is oriented with the supporting surface below the gel. Crops are resized without changing aspect ratio and brightness is normalized against the background.

Write `/workspace/answer.json` as a single JSON object containing exactly the keys `P01` through `P10`. Each value must be the string `flight` for a free-fall exposure or `ground` for a ground reference. There must be five of each. All ten must be correct for credit.
