# Which two glimpses of water belong to the same robot trip?

A robot carried an upright, open cylinder of water along 15 paths. A camera moved with the cylinder. Only two narrow vertical strips of each recording are available, one to the left and one to the right of the centre. The strips and motion logs have been shuffled independently. Reunite each trip's two strips with its motion log.

In `/workspace/strips/`, L01–L15 and R01–R15 are PNG sheets. Each sheet shows 24 consecutive colour frames in reading order, eight per row, at 24000/1001 frames per second. Each frame is 30 pixels wide and 124 high. The two strips from the same trip cover exactly the same frames. Their start time in the trip is unknown.

The cup has a 50 mm inner radius and a resting depth of 70 mm. The resting surface is near row 96 in a frame, with about 2.8 pixels per mm vertically. Each view ends about 10 mm below the resting level. The surface can move outside the view. The strips are centred about 25 mm to either side of the axis, each spanning about 10 mm. The view is from the side. Water at different depths along the line of sight can overlap. The cup's orientation is fixed, with positive y to the right and positive z up.

In `/workspace/motion/`, M01–M15 are CSV files giving time from the start in seconds and commanded x, y and z accelerations in m/s². Each trip starts from rest. Some commands have identical horizontal motion.

Write one JSON object to `/workspace/answer.json`. Use all 30 strip IDs as keys and the corresponding motion IDs as string values, without file extensions. Each motion must occur once among the L keys and once among the R keys. For example, a fictitious pair would contribute `"L97": "M99"` and `"R98": "M99"`. All 30 assignments must be correct.
