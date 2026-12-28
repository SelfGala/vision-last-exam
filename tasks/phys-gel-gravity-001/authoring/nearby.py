"""Check the same two rules at offsets 0 to 5 in the recorded FFV1 streams."""
import argparse
import hashlib
from pathlib import Path
import subprocess

import cv2 as cv
import numpy as np

from rebuild import prepare, ASSETS, HERE
from controls import bands, classify, load, metrics, widths


def pictures(header, block, row):
    result = subprocess.run([
        "ffmpeg", "-loglevel", "error", "-threads", "1", "-i", "pipe:0",
        "-frames:v", "6", "-threads", "1", "-vcodec", "png",
        "-f", "image2pipe", "pipe:1"
    ], input=header + block, capture_output=True)
    end = bytes.fromhex("0000000049454e44ae426082")
    parts = result.stdout.split(end)[:-1]
    if len(parts) != 6:
        raise RuntimeError((row["file"], result.stderr[-250:]))
    frames = [cv.imdecode(np.frombuffer(part + end, np.uint8), 0) for part in parts]
    assert hashlib.sha256(frames[0].tobytes()).hexdigest() == row["frame_pixel_sha256"]
    return np.stack([prepare(frame, row["file"]) for frame in frames])


def read(folder, row):
    marker = bytes.fromhex("1f43b675")
    with (folder / row["file"]).open("rb") as f:
        header = f.read(2400).split(marker, 1)[0]
        f.seek(row["cluster"])
        block = f.read(12000000)
    assert block.startswith(marker)
    return pictures(header, block, row)


def compare(images):
    groups = load(ASSETS / "setups.json")
    key = load(HERE.parent / "tests/gt.json")
    for p in key:
        assert np.array_equal(images[p][0], cv.imread(str(ASSETS / (p + ".png")), 0))
    for k in range(6):
        narrow, pred, gaps = {}, {}, []
        for g in groups.values():
            ids = g["images"]
            order = sorted(ids, key=lambda p: (widths(images[p][k], 30, False), p))
            for i, p in enumerate(order):
                narrow[p] = "flight" if i < len(order) // 2 else "ground"
            values = {p: metrics(images[p][k], g["bottom"]) for p in ids}
            pred.update(classify(values))
            for subset in bands(values):
                scores = sorted(values[p][1] for p in subset)
                n = len(scores) // 2
                gaps.append(scores[n] - scores[n - 1])
        changed = sum(not np.array_equal(v[k], v[0]) for v in images.values())
        yield dict(offset=k, changed=changed, gap=min(gaps),
                   row116=sum(narrow[p] == key[p] for p in key),
                   reference=sum(pred[p] == key[p] for p in key))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    takes = load(HERE / "source.json")["takes"]
    for result in compare({p: read(args.folder, row) for p, row in takes.items()}):
        print(result)
