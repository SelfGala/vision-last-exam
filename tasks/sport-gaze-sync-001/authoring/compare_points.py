"""Review selected alternatives. This is an audit with manual frame labels.

Run `python compare_points.py` next to replay_evidence.py.  Only the latter
searches the reference without knowing the shortlisted points.
"""

import csv
import json
from pathlib import Path

import numpy as np

from replay_evidence import extract, gf

HERE = Path(__file__).resolve().parent
ASSETS = HERE.parent / "environment" / "assets"
# Inspect reference.mp4 at normal frame size. Each row describes the final
# over-table pass, first visible floor contact (approx), next edit, next toss.
# Signs are in screen coordinates. Frame numbers are zero-based.
POINTS = [
    ("right", 675.8, 700.5, 757, 825),
    ("right", 10912.0, 10924.5, 11017, 11063),
    ("left", 7989.6, None, 8097, 8146),
    ("right", 16912.6, 16935, 16979, 17024),
]


def check_clock():
    with (HERE / "registration.csv").open(encoding="utf8", newline="") as stream:
        pairs = list(csv.DictReader(stream))
    assert len(pairs) == 31
    assert all(int(p["source_frame"]) - int(p["edit_frame"]) == 102 for p in pairs)
    assert all(float(p["mae"]) < float(p["next_mae"]) for p in pairs)
    anchor = next(int(p["source_frame"]) for p in pairs if int(p["edit_frame"]) == 810)
    start = anchor * 1001 / 30000 - (539 - 308) * 1617301 / (90000 * 539)
    lo, hi = start - 0.54, start + 1.04
    truth = json.loads((HERE.parent / "tests/gt.json").read_text(encoding="utf8"))
    apex = truth["last_apex_seconds"]
    assert abs(truth["start_seconds"] - start) < 0.000001
    assert truth["start_min"] <= lo < hi <= truth["start_max"]
    assert hi < apex < lo + 5.5
    print("Conditional on 27 s at the end of capture, no further reporting delay")
    print(f"nominal {start:.6f} s, onset [{lo:.6f}, {hi:.6f}), "
          f"earliest end minus apex {lo + 5.5 - apex:.6f} s")


def compare():
    tracks = extract(ASSETS, (316, 148, 551, 146))
    x = (tracks[:, 11] - tracks[:, 6]) / 2
    y = (tracks[:, 7] + tracks[:, 12]) / 2
    sweep = int(np.argmax(gf(x, 1.6, order=1)))
    vertical = gf(y, 2)
    print("Eye frames (right sweep, early and later downward peaks, minimum y)")
    print(sweep, int(np.argmax(vertical[:68])),
          77 + int(np.argmax(vertical[77:])), int(np.argmin(vertical)))
    print("Align the last crossing to the sweep without assuming a cut delay.")
    print("apex | direction | floor | edit | toss  (eye-frame units)")
    for direction, cross, bounce, cut, apex in POINTS:
        def position(frame):
            return "-" if frame is None else f"{sweep + (frame - cross) * 1.001:.1f}"

        print(apex, direction, position(bounce), position(cut), position(apex), sep=" | ")


if __name__ == "__main__":
    check_clock()
    compare()
