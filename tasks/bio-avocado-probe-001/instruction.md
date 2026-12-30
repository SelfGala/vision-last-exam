How far could a straight 2 mm probe travel entirely in air inside this intact avocado?

An industrial X-ray scanner rotated one real fruit about a vertical axis. Locate the longest straight span that can fit inside its internal air pockets, allowing for the probe's radius. A bend in a pocket can stop the probe even where the pocket itself continues. Outside air does not count. The question concerns the space already inside the fruit, with no requirement on how to insert the probe.

The 24 radiographs in /workspace are taken every 15 degrees. The number in each filename is its angle. The 380-row, 478-column PNGs contain measured line integrals. Read each as single-channel unsigned 16-bit, then divide by 40000 and subtract 0.1. This undoes the display encoding.

Geometry

- The reference grid has 478 columns x, 478 rows y and 380 levels z. Voxel centres have integer indices starting at 0. One step is 0.228093852 mm on each axis.
- Let X = x - 238.5, Y = y - 238.5 and Z = z - 189.5. The positive x direction is rightward at 0 degrees, positive y is rightward at 90 degrees and positive z is down.
- For angle t in degrees, set U = X cos(t) + Y sin(t), W = -X sin(t) + Y cos(t), and m = 3669.786 / (3669.786 + W). The nominal detector pixel centre is (column, row) = (238.0 + m U, 189.5 + m Z). The images are in this orientation. Their outer field includes the sample holder.
- On a separate calibration fruit scanned with the same angular spacing, a smoothed cone-beam reconstruction gave a median soft-material attenuation of 0.00567 per voxel. The median intensity halfway between neighbouring air and material labels was 0.0050 per voxel. These are approximate calibration values. Very small cavities and interfaces both show partial volume effects.

Write /workspace/answer.json as a JSON object with just the key "probe". Its value is a pair of endpoints in either order. Each endpoint is an array of exactly three JSON integers [x, y, z] in the stated grid. Extra keys, duplicate keys, booleans or floating-point coordinates are invalid.

The withheld full CT uses a separate label for internal air. At each grid point define clearance as its Euclidean distance to the nearest grid point not labelled internal air, in millimetres. Interpolate clearance trilinearly. Test 513 equally spaced positions along the centre line including both endpoints.

The nominal optimum is the maximum endpoint distance over all integer endpoint pairs with at least 1.0 mm clearance at every sample. For reward 1, the submitted length must differ from that optimum by at most four grid steps and the smallest sampled clearance must be at least 1.0 mm minus two grid steps. Both bounds are inclusive. The allowances cover boundary localization at the two ends and along the shaft. Otherwise reward is 0.
