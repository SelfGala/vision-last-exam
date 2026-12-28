An RC car bounced across a park. Each pair of photos is just one frame interval apart. Can you put the two photos in time order and identify the exact jolt recorded by the car's gyroscope?

There are 228 pairs in `/workspace/pairs/`, each named by a pair ID and letters A and B. Each pair consists of two consecutive frames in unknown order, taken by a rigid forward-facing camera as the car drove forward. There is one corresponding gyroscope record per pair in `/workspace/gyro.csv`. Match each record exactly once. Pair IDs and record IDs are independently shuffled.

The camera recorded 1920 × 1080 at 30000/1001 frames per second. Images were reduced to 576 × 324, without cropping. Readout runs from top to bottom in 31.6698 ms. The gyro values are angular velocities in rad/s, bias-corrected and expressed in camera coordinates (+x right, +y down, +z forward, right-hand rule). Within every record, time is in milliseconds relative to the nominal start of the earlier frame. Allow a few milliseconds of camera timing uncertainty.

`/workspace/camera.json` gives the native-resolution intrinsics K, normalized distortion centre wc, distortion parameter lgamma, readout in seconds and frame rate. To unproject a native pixel, apply inverse K, take its first two coordinates and subtract wc. Replace the radius r of this vector by tan(lgamma × r) / (2 tan(lgamma / 2)), keeping its direction, then add wc and append 1.

Write one JSON object to `/workspace/answer.json`. For each pair ID give [record ID, letter of the earlier frame]. A fictitious entry is `{"P999":["G998","B"]}`. All 228 matches and time orders must be correct.
