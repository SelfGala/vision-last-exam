# Who is passing something to whom?

Two people pass six different objects between them, one object per take. In the middle of each handover, while both people are involved, the picture has been split into two narrow views. The hands, the object and the entire gap between the people are hidden. Can you put each pair of sleeves back together?

The same giver stands on the left and the same receiver on the right throughout. Each `Give*.avi` shows part of the giver and each `Take*.avi` part of the receiver. Light dots on the dark clothing are physical motion capture markers. Both crops are in grayscale. Bright background areas have been flattened to reduce room and lighting cues. A Gaussian blur (sigma 3 pixels) followed by intensity rounding to steps of 8 reduces fine texture and compression cues. All clips contain nine consecutive frames from the same fixed camera at 30 fps, with the original orientation and pixel scale. Matching views come from exactly the same nine exposures. The camera looks slightly down at the handover, so the two arms of a person can appear at different heights.

Find the one-to-one pairing of the simultaneous clips. The two sets are independently shuffled. No object names, actor identities or time offsets are requested.

Write one JSON object to `/workspace/answer.json`. Use the keys `Give01` through `Give06` exactly once and use each value `Take01` through `Take06` exactly once. Omit file extensions. An unrelated example pair would be `"Give99": "Take98"`.

The reward is 1 if all six pairs are correct, otherwise 0. Use only the supplied material.
