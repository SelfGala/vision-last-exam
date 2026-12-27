# Which voice fragments belong to these tongue movements?

A set of short voice recordings got separated from their matching real-time MRI clips. Can you put them back together without seeing the speaker's lips?

Every recording is ordinary English speech from the same adult in the same scanner. The MRI crops show the interior of the vocal tract in the midsagittal plane, with the front of the mouth towards image left and the palate above the tongue. A dark space is air. The speaker's outer face is excluded. The native resolution is low, and scanner noise remains in the sound.

All files are in /workspace. The silent files V01.avi through V09.avi each contain 16 consecutive frames at 23.18 frames per second. S01.wav through S09.wav are the corresponding microphone excerpts, sampled at 16 kHz, in a different order. Each sound covers exactly one of the nine video windows, to the nearest audio sample. No excerpt has been reversed, time stretched or deliberately shifted. The two modalities use the original recording synchronization. Small residual measurement offsets, natural anticipation in articulation and individual sounds spanning a clip boundary are possible.

Write /workspace/answer.json as one UTF-8 JSON object with exactly nine keys, V01 through V09. The value for each key is the corresponding sound identifier S01 through S09. Use each sound identifier exactly once. Omit file extensions. IDs are case-sensitive. Do not include additional keys, duplicate keys or prose.

The score is 1 if every pair is correct and 0 otherwise.
