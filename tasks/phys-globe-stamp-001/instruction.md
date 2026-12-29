# Where did the mark on the back of the globe go?

Imagine a dot painted on the **far side** of a desk globe at the first photograph of each take. It stays on the same spot on the printed surface. The dot is invisible. Follow it as a hand spins the globe, sometimes moving the stand too.

There are three independent takes A, B and C. The numbered JPEGs under /workspace/A, /workspace/B and /workspace/C are in capture order, starting with 000.jpg, at about 15 frames per second. Each camera is stationary within a take. The support can translate and turn on the table. The ball rotates freely about its tilted axis in that support.

Use right-handed camera coordinates with x right, y down and z away from the camera. At frame 000 of each take the unit vector from the globe centre to the dot is [0, 0, 1], parallel to the optical axis. Track its orientation about the moving centre. Translation of the centre alone does not change the vector. The result is three-dimensional even when the dot is on the front.

/workspace/camera.json gives the original OpenCV intrinsics K, distortion coefficients, and for each take the last frame index, the approximate unit vector from the centre toward the lower end of the axle in frame 000 and the upward table normal. The pictures have been cropped by removing 48 rows at the top and 60 at the bottom. The horizontal coordinates are unchanged. No rotation measurements after frame 000 are supplied.

Write /workspace/answer.json as a single UTF-8 JSON object with one entry for every positive frame number divisible by 6 in each take. The key is the take letter followed by the three-digit frame number. Use all 58 keys exactly once without extras or padding. Each value is a three-element array [x, y, z] of finite numbers with Euclidean length in [0.98, 1.02]. Angles are measured between the normalized prediction and the reference vector. Reward is 1 only when every angle is at most 8 degrees and their root mean square across all 58 queries is at most 4 degrees. Otherwise it is 0.
