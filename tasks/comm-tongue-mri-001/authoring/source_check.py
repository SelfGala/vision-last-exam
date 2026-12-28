"""Rebuild the nine speech pairs from the original USC-TIMIT AVI files."""
from pathlib import Path
from fractions import Fraction
from collections import defaultdict
import hashlib
import json
import subprocess
import sys
import wave

import cv2 as cv
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
FILES = ROOT / "environment/assets"
RATE = Fraction(1159, 50)
SR = 16000


def decode(file):
    cap = cv.VideoCapture(str(file))
    assert abs(cap.get(cv.CAP_PROP_FPS) - float(RATE)) < 1e-4
    frames = []
    while True:
        ok, image = cap.read()
        if not ok:
            break
        frames.append(image[:, :, 0])
    cap.release()
    return np.stack(frames)


def read_pcm(file):
    with wave.open(str(file), "rb") as w:
        assert (w.getnchannels(), w.getsampwidth(), w.getframerate()) == (1, 2, SR)
        return w.readframes(w.getnframes())


def main():
    groups = defaultdict(list)
    mapping = {}
    for row in json.loads((HERE / "windows.json").read_text(encoding="utf8")):
        groups[row["source"]].append(row)
        mapping[row["video"]] = row["audio"]
    assert len(mapping) == len(set(mapping.values())) == 9
    assert len(groups) == 3 and all(len(rows) == 3 for rows in groups.values())
    assert mapping == json.loads((ROOT / "tests/gt.json").read_text(encoding="utf8"))
    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    for name, rows in groups.items():
        if folder:
            file = folder / name
            digest = hashlib.sha256(file.read_bytes()).hexdigest()
            assert all(row["sha256"] == digest for row in rows)
            raw = decode(file)
            pcm = subprocess.check_output([
                "ffmpeg", "-v", "error", "-i", str(file), "-vn",
                "-ar", str(SR), "-ac", "1", "-f", "s16le", "-",
            ])
        end = 0
        for row in sorted(rows, key=lambda item: item["frame"]):
            t, n, offset, count = (row[k] for k in ("frame", "frame_count", "sample", "sample_count"))
            assert t >= end and n == 16
            end = t + n
            assert offset == round(t * SR / RATE)
            assert count == round(n * SR / RATE) == 11044
            video = decode(FILES / (row["video"] + ".avi"))
            audio = read_pcm(FILES / (row["audio"] + ".wav"))
            assert video.shape == (16, 32, 28) and len(audio) == 2 * count
            if folder:
                assert np.array_equal(video, raw[t:end, 19:51, 23:51]), row["video"]
                assert audio == pcm[2*offset:2*(offset+count)], row["audio"]
    print("Verified 3 recordings, 9 distinct windows and the 9 source pairs.")
    if folder:
        print("All 144 MRI frames and 99,396 PCM samples agree with the originals.")


if __name__ == "__main__":
    main()
