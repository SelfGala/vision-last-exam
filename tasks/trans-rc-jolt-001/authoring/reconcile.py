"""Reproduce the sampling, timing and labels from the GoPro-IMU dataset directory."""
from pathlib import Path
import hashlib
import json
import re
import sys

import cv2 as cv
import h5py
import numpy as np

from clock410 import pairs, phase, sensor_time
from selection import select

HERE = Path(__file__).resolve().parent
ASSETS = HERE.parent / "environment" / "assets"
SOURCE = json.loads((HERE / "source.json").read_text(encoding="utf-8"))
CAMERA = json.loads((ASSETS / "camera.json").read_text(encoding="utf-8"))


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for piece in iter(lambda: fh.read(1048576), b""):
            h.update(piece)
    return h.hexdigest()


def inertial(folder):
    calibration = (folder / "calibration.yml").read_text(encoding="utf-8")
    values = {k: float(v) for k, v in re.findall("([a-z_]+): *([-0-9.e+]+)", calibration)}

    def vector(name):
        return np.array([values[name + "_" + axis] for axis in "xyz"])

    with h5py.File(folder / "imu.h5") as h:
        time = h["time"][...]
        signal = h["gyro"][...].T
    omega = (signal - vector("gbias")) @ cv.Rodrigues(vector("rot"))[0].T
    return time, values["time_offset"], omega


def session(root, key, name, answers):
    folder = root / name
    count = CAMERA["frame_counts"][key]
    entries = [r for r in SOURCE["bursts"] if r["session"] == key]
    raw, offset, gyro = inertial(folder)
    # Keep the original sampling clock separate from the final synchronized traces.
    idx = np.flatnonzero(np.isfinite(raw))
    period = np.polyfit(idx, raw[idx], 1)[0]
    original = np.arange(len(raw)) * period - offset
    selected = select(original, gyro, count, name)
    assert sorted((r["first"], r["excitation_rad"]) for r in entries) == [
        (f, round(strength, 9)) for f, strength in selected]

    blocked = {start + i for start, _ in selected for i in range(5)}
    valid = pairs(count, blocked)
    clock = SOURCE["clock"][key]
    assert valid == clock["calibration_pair_starts"]
    assert all(not {i, i+1}.intersection(blocked) for i in valid)
    times, breaks = sensor_time(raw, offset)
    assert breaks.tolist() == clock["gap_indices"]
    video = folder / "video.mp4"
    shift = phase(video, valid, times, gyro, CAMERA)
    # Decoder rounding can move the minimum by a millisecond.
    assert abs(shift - clock["phase_ms"]) <= 1
    samples = np.loadtxt(ASSETS / (key + ".csv"), delimiter=",", skiprows=1)
    ms = np.arange(-10, int(np.ceil(count * 1001/30)) + 11)
    assert np.array_equal(samples[:, 0], ms)
    t = (ms + clock["phase_ms"]) * .001
    expected = np.column_stack([np.interp(t, times, w) for w in gyro.T])
    assert np.abs(expected - samples[:, 1:]).max() <= .00000051

    frames = {}
    for row in entries:
        pid, f, order = row["id"], row["first"], row["slots"]
        assert pid not in answers and sorted(order) == list("-ABCD")
        assert order.index("-") in (1, 2, 3)
        for i, letter in enumerate(order):
            if letter != "-":
                assert f+i not in frames
                frames[f+i] = ASSETS / "burst" / (pid + "_" + letter + ".jpg")
        answers[pid] = [key, f, order]

    cap = cv.VideoCapture(str(video))
    assert int(cap.get(cv.CAP_PROP_FRAME_COUNT)) == count
    for f in range(max(frames) + 1):
        assert cap.grab()
        if f in frames:
            ok, image = cap.retrieve()
            assert ok
            gray = cv.cvtColor(image, cv.COLOR_BGR2GRAY)
            small = cv.resize(gray, (576, 324), interpolation=cv.INTER_AREA)
            data = cv.imencode(".jpg", small, [cv.IMWRITE_JPEG_QUALITY, 78])[1]
            mine = cv.imdecode(data, 0)
            supplied = cv.imread(str(frames[f]), 0)
            assert cv.absdiff(mine, supplied).mean() < 1.
    cap.release()
    print(key, name, len(entries), "bursts,", len(valid), "held-out pairs, phase", shift, "ms")


def check(root):
    cv.setNumThreads(1)
    for path, expected in SOURCE["files"].items():
        assert digest(root / path) == expected, path
    assert CAMERA["frame_counts"] == SOURCE["frames"]
    with h5py.File(root / "camera_parameters.h5") as h:
        for key in ("K", "lgamma", "wc", "readout"):
            assert np.allclose(h[key][...], CAMERA[key])
        assert h["size"][...].tolist() == [1920, 1080]
        assert round(CAMERA["fps"], 2) == h["fps"][...]
    answers = {}
    for key, name in SOURCE["sessions"].items():
        session(root, key, name, answers)
    truth = json.loads((HERE.parent / "tests" / "gt.json").read_text())
    assert len(answers) == 111 and answers == truth
    print("All 444 photographs, four logger series and 111 labels agree.")


if __name__ == "__main__":
    check(Path(sys.argv[1]))
