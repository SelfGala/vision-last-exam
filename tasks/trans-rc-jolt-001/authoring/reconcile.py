"""Reconcile source measurements with the task. See README for the input path."""
import hashlib
import json
import sys
from pathlib import Path

import cv2 as cv
import numpy as np

here = Path(__file__).resolve().parent
src = json.loads((here/"source.json").read_text(encoding="utf-8"))
assets = here.parent/"environment"/"assets"
recorded = json.loads((here.parent/"tests"/"gt.json").read_text(encoding="utf-8"))
raw = Path(sys.argv[1])
cv.setNumThreads(1)


def sha(path):
    with path.open("rb") as handle:
        digest = hashlib.sha256()
        for part in iter(lambda: handle.read(1048576), b""):
            digest.update(part)
        return digest.hexdigest()


import csv
import re
import h5py


def check():
    trial = raw/"rccar_barn1"
    for name, expected in src["files"].items():
        path = trial/name if (trial/name).is_file() else raw/name
        assert sha(path) == expected
    desc = (trial/"calibration.yml").read_text(encoding="utf-8")
    val = {k:float(v) for k,v in re.findall("([a-z_]+): *([-0-9.e+]+)",desc)}
    def vector(name):
        return np.array([val[name+"_"+axis] for axis in "xyz"])
    with h5py.File(trial/"imu.h5") as h:
        t = h["time"][...]
        w = h["gyro"][...].T
    valid = np.isfinite(t)
    period = np.polyfit(np.arange(len(t))[valid], t[valid], 1)[0]
    times = np.arange(len(t))*period - val["time_offset"]
    gyro = (w-vector("gbias")) @ cv.Rodrigues(vector("rot"))[0].T
    ms = np.arange(-10,80)
    rows = {}
    with (assets/"gyro.csv").open(encoding="utf-8") as reader:
        for q in csv.DictReader(reader):
            rows.setdefault(q["id"],[]).append([float(q[x]) for x in ("ms","wx","wy","wz")])
    assert len(rows) == 228
    files, answers = {}, {}
    frames = [e["f"] for e in src["records"]]
    assert frames == list(range(36,720,3))
    for e in src["records"]:
        t = e["f"]*1001/30000 + ms*.001
        rates = np.column_stack([np.interp(t,times,signal) for signal in gyro.T])
        stored = np.array(rows[e["record"]])
        assert np.array_equal(stored[:,0],ms)
        assert np.max(abs(rates-stored[:,1:])) < .00000051
        for letter in "AB":
            num = e["f"]+int(letter != e["first"])
            files[num] = assets/"pairs"/(e["pair"]+"_"+letter+".jpg")
        answers[e["pair"]] = [e["record"],e["first"]]
    assert answers == recorded
    cap = cv.VideoCapture(str(trial/"video.mp4"))
    for frame in range(max(files)+1):
        assert cap.grab()
        if frame in files:
            ok, frame_bgr = cap.retrieve()
            assert ok
            gray = cv.cvtColor(frame_bgr,cv.COLOR_BGR2GRAY)
            small = cv.resize(gray,(576,324),interpolation=cv.INTER_AREA)
            encoded = cv.imencode(".jpg",small,[cv.IMWRITE_JPEG_QUALITY,78])[1]
            ours = cv.imdecode(encoded,0)
            sent = cv.imread(str(files[frame]),0)
            # Allow different OpenCV/FFmpeg builds to differ in rounding.
            assert np.mean(cv.absdiff(ours,sent)) < 1.0
    cap.release()
    print("All 456 frames, orders and 228 calibrated gyroscope traces agree.")


if __name__ == "__main__":
    check()
