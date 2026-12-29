# The counter's broken spreadsheet

An inspector counted stock by tapping the middle of the visible part of each piece in a photograph. An export split some taps into batches of three. Within a batch the horizontal and vertical coordinates got separated. Can you put each tap back together?

The 15 photographs P01.png through P15.png and log.json are in /workspace. In views, each photograph has a few intact example taps [x,y] that illustrate placement and a pitch in pixels, the typical nearest-neighbour spacing of the recorded centres. Coordinates are integer pixels measured from (0,0) at the top left, increasing right and down.

Each entry in batches gives the photograph and two lists x and y. Match the three x values one-to-one to the three y values in that batch. Their list orders are independent. A tap marks a different piece each time, including across batches for one photograph. The log is partial. Untapped pieces can be present. For a bead or cereal ring the middle can fall inside its hole. Follow the visible part of a partly covered object. The marks are human clicks, so allow small placement differences. Each wrong crossing is at least 0.60 pitch from any original recorded centre in the photograph.

Write /workspace/answer.json as one UTF-8 JSON object containing T001 through T132 exactly once, with no extra or padded keys. For each batch, in the supplied x order, return the one-based positions of its corresponding y values as a three-element array of integers. Use each of 1, 2 and 3 exactly once in each array. Reward is 1 only for all 132 batches correct, otherwise 0.
