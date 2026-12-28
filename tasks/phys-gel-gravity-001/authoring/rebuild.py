"""Reconstruct one or more published PNGs from local copies of the original MKVs.

Usage: python authoring/rebuild.py /path/to/source_directory P01 P04
Place the metadata.tar.gz archive next to the MKV files. No network access.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tarfile

import cv2 as cv
import numpy as np


HERE = Path(__file__).resolve().parent
ASSETS = HERE.parent / "environment/assets"


def check_file(path, expected):
    method, digest = expected.split(":")
    h = hashlib.new(method)
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(4 * 1024 * 1024), b""):
            h.update(chunk)
    assert h.hexdigest() == digest, path


def first_picture(path, row):
    # The recorded offset is a Matroska cluster boundary. The first picture
    # in these FFV1 clusters is independently decodable using the file header.
    marker = bytes.fromhex("1f43b675")
    with path.open("rb") as f:
        header = f.read(2400)
        header = header[:header.index(marker)]
        offset = row["bytes"] * row["sample_percent"] // 100
        f.seek(offset)
        prefix = f.read(row["cluster"] - offset + len(marker))
        assert offset + prefix.index(marker) == row["cluster"]
        f.seek(row["cluster"])
        chunk = f.read(6100000)
    assert chunk.startswith(marker)
    result = subprocess.run([
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-threads", "1",
        "-i", "pipe:0", "-frames:v", "1", "-f", "image2pipe", "-vcodec", "png", "pipe:1"
    ], input=header + chunk, capture_output=True, check=True)
    image = cv.imdecode(np.frombuffer(result.stdout, np.uint8), cv.IMREAD_GRAYSCALE)
    assert hashlib.sha256(image.tobytes()).hexdigest() == row["frame_pixel_sha256"]
    return image


def prepare(frame, name):
    suffix = name.split("_")[-1].split(".")[0]
    setup = suffix[:2] + suffix[-1]
    image = np.rot90(frame, 1 if setup == "c2W" else -1).copy()
    h, w = image.shape
    stripe = (image[:, int(0.35*w):int(0.65*w)] < 60).sum(axis=0)
    x = round(np.mean(np.flatnonzero(stripe > 0.8 * stripe.max()))) + int(0.35*w)
    profile = np.quantile(image, 0.85, axis=1)
    y = np.flatnonzero((np.arange(h) > h * 0.6) & (profile < 112))[0]
    s = {"c2E": 221, "c2W": 411, "c3E": 231, "c3W": 422}[setup]
    x = np.clip(x, s, w-s)
    gap = round(s * 10 / 146)
    crop = image[y-s+gap:y+gap, x-s:x+s]
    if crop.shape[0] < s:
        crop = image[y-s+3:y+3, x-s:x+s]
    assert crop.shape == (s, 2*s)
    normal = cv.resize(crop, (292, 146), interpolation=cv.INTER_AREA).astype(float)
    gain = 162. / np.median(normal[8:24, 62:112])
    return np.clip(normal * gain, 0, 255).round().astype(np.uint8)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("ids", nargs="*")
    parser.add_argument("--metadata-only", action="store_true",
                        help="Check the small metadata archive without downloading the videos.")
    args = parser.parse_args()
    source = json.loads((HERE / "source.json").read_text(encoding="utf-8"))
    archive = args.folder / "metadata.tar.gz"
    check_file(archive, source["metadata_archive"])
    key = json.loads((HERE.parent / "tests/gt.json").read_text(encoding="utf-8"))
    with tarfile.open(archive) as tar:
        for label in args.ids or source["takes"]:
            row = source["takes"][label]
            name = row["file"]
            meta = json.loads(tar.extractfile("metadata/" + name[:-4] + ".json").read())
            assert meta == row["metadata"]
            assert key[label] == ("flight" if meta["g"] == 0 else "ground")
            if args.metadata_only:
                print(label, "gravity and experiment metadata verified")
                continue
            path = args.folder / name
            check_file(path, row["checksum"])
            frame = first_picture(path, row)
            rebuilt = prepare(frame, name)
            packaged = cv.imread(str(ASSETS / (label + ".png")), cv.IMREAD_GRAYSCALE)
            assert np.array_equal(rebuilt, packaged), label
            print(label, "pixels and metadata verified")


if __name__ == "__main__":
    main()
