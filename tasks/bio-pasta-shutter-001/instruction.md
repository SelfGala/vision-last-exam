# Which piece came out of the pasta roller first?

A cook feeds a single rope of dough into a hand roller. Fifteen new pieces of cavatelli join the ones already on the board. They skid, bounce and sometimes push older ones aside. Recover the order in which the fifteen new pieces **came out of the roller**, even when their order of coming to rest is different.

Everything is under /workspace. start.png and finish.png are the first and last photographs of the board, frames 0 and 135. Each entry of pins.json gives an interior pixel [x,y] on a different new piece in finish.png. Coordinates start at (0,0) at the top left and increase right and down. The fifteen releases took place in frames 6, 14, 23, 31, 39, 47, 55, 66, 74, 82, 90, 102, 109, 117 and 127. These refer to formation at the roller, which is above this crop. Motion on the board can continue after the next release. The board was stabilized digitally, with some residual drift.

The individual intermediate photographs are unavailable. Instead, k1.png through k7.png are seven coded long exposures of **the same take**, integrated digitally. At a pixel let L(t) be the grayscale level of stabilized frame t, in [0,255]. In kK.png the stored value in channel c is the nearest integer to

    (256 / 136) * sum over t = 0,...,135 of
        L(t) * (1 + cos(2*pi*K*t/136 - 2*pi*c/3)).

Use c = 0, 1, 2 for red, green, blue, respectively. These are unsigned 16-bit images. The endpoints are in ordinary 8-bit colour. Each exposure covers the entire run.

Write /workspace/answer.json as one UTF-8 JSON object with every piece ID P01 through P15 exactly once. No extra keys or whitespace inside key names. Each value must be its integer release rank, 1 for first through 15 for last. Use each rank once. Reward is 1 only if all fifteen ranks are correct, otherwise 0.
