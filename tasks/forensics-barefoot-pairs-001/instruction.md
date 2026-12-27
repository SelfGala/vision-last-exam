# Which bare footprints belong together?

Eighteen people each took a barefoot walk across a pressure plate. The left and right records have been separated and independently shuffled. Reunite each left print with the right print from the same walker. No names or outside references are needed.

- `L01.png` through `L18.png` are left prints and `R01.png` through `R18.png` are right prints. Each person appears exactly once in each set.
- Each image is a 16-bit grayscale peak-pressure map from a real step. At every sensor, the intensity is proportional to the highest measured pressure during that step, normalized so the peak of each foot is white. Black means zero pressure or outside the recording.
- Each cell is 6 pixels wide and 9 pixels high to preserve its physical aspect ratio. All files use the same physical scale. The toes point roughly up, with each foot retaining its actual angle on the plate. The two feet can have different angles, contact patterns and toe loads. These are separate measurements.

Write `/workspace/answer.json` as one JSON object with exactly the keys `L01` through `L18`. Each value must be the corresponding right image ID without its extension, using each of `R01` through `R18` exactly once. For example, an unrelated pair would contribute `"L99": "R76"`.

All eighteen pairs must be correct for reward 1. Otherwise the reward is 0. Use only the provided files.
