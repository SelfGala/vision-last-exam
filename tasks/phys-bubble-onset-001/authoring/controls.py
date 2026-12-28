"""Predict the held-out rupture and check which frames support the estimate."""
from pathlib import Path
import sys

import cv2 as cv
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "solution"))
from solver import geometry, rim, estimate


def main():
    folder = ROOT / "environment/assets"
    before = cv.imread(str(folder / "before.png"), 0)
    cx, cy, radius, contact = geometry(before)
    print("cap centre, radius, contact row", cx, cy, radius, contact)
    frames = [cv.imread(str(p), 0) for p in sorted(folder.glob("Rim*.png"))]
    slopes, levels = np.array([rim(a, cx, 157, 100, cy - radius) for a in frames]).T
    columns = cx - radius * slopes / np.hypot(1, slopes)
    angles = np.arccos((levels - cy) / radius)
    zero = np.arccos((contact - cy) / radius)
    times = np.arange(len(frames))

    def fit(indices):
        speed, intercept = np.polyfit(times[indices], angles[indices], 1)
        m = np.median(slopes[indices])
        x = cx - radius * m / np.hypot(1, m)
        return x, (intercept - zero) / speed, speed, intercept

    x, age, speed, intercept = fit(times)
    print("index, slope, upper y, projected x, angular residual in frames")
    for t in times:
        error = (angles[t] - (intercept + t * speed)) / speed
        print(t, *[f"{n:.5f}" for n in (slopes[t], levels[t], columns[t], error)])
    print("estimated column, age and radians/frame", x, age, speed)
    fits = np.array([fit(np.delete(times, i)) for i in times])
    heldout = (angles - (fits[:, 2] * times + fits[:, 3])) / fits[:, 2]
    print("drop one exposure, x range", fits[:, 0].min(), fits[:, 0].max())
    print("drop one exposure, age range", fits[:, 1].min(), fits[:, 1].max())
    print("largest omitted-frame residual", abs(heldout).max())
    # A straight line in image height ignores the curvature of the cap.
    dy, y0 = np.polyfit(times, levels, 1)
    print("linear in y, estimated age", (y0 - contact) / dy)
    print("vertical projection with zero tilt, estimated x", cx)
    print("contact row sensitivity, ages",
          [(int(h), round(float((intercept - np.arccos((h-cy)/radius))/speed), 3))
           for h in (contact-1, contact, contact+1)])


    if len(sys.argv) > 1:
        # Hold the geometry and estimator fixed and slide the release window.
        import hashlib
        import json
        source = json.loads((ROOT / "authoring/source.json").read_text())
        path = Path(sys.argv[1])
        assert hashlib.sha256(path.read_bytes()).hexdigest() == source["sha"]
        cap = cv.VideoCapture(str(path))
        data = []
        for _ in range(source["begin"] + 4 + len(frames)):
            ok, img = cap.read()
            assert ok
            data.append(img[:, :, 0])
        cap.release()
        print("first index, x, age, inferred onset, both within tolerance")
        first = source["begin"]
        event = source["selected"]
        for i in range(first - 4, first + 5):
            px, n = estimate((cx, cy, radius, contact), data[i:i+len(frames)])
            hit = abs(round(px) - event["x"]) <= 5 and abs(i - round(n) - event["frame"]) <= 1
            print(i, round(px, 3), round(n, 3), i - round(n), hit)
            assert hit


if __name__ == "__main__":
    main()
