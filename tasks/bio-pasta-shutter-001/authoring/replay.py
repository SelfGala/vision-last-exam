"""Replay from VISTA. Arguments: RGB directory, indexed mask directory, transformation JSON."""
from PIL import Image
import hashlib
import json
import sys
from pathlib import Path

import cv2 as cv
import numpy as np

HERE = Path(__file__).resolve().parent
TASK = HERE.parent
ASSETS = TASK / "environment" / "assets"


def load(p):
    return json.loads(p.read_text(encoding="utf-8"))


def digest(p):
    h = hashlib.sha256()
    with p.open("rb") as fp:
        for block in iter(lambda: fp.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


source = load(HERE / "source.json")
manifest = load(HERE / "manifest.json")
oracle = load(TASK / "solution" / "records.json")


def check_image(name, a, quality=94):
    ext = Path(name).suffix
    settings = ([cv.IMWRITE_JPEG_QUALITY, quality] if ext == ".jpg"
                else [cv.IMWRITE_PNG_COMPRESSION, 6])
    encoded = cv.imencode(ext, a, settings)[1]
    if hashlib.sha256(encoded).hexdigest() != manifest[name]:
        actual = cv.imread(str(ASSETS / name), cv.IMREAD_UNCHANGED)
        simulated = cv.imdecode(encoded, cv.IMREAD_UNCHANGED)
        delta = np.abs(actual.astype(float) - simulated)
        assert delta.max() <= 3 and delta.mean() < 0.02, (name, delta.max(), delta.mean())
        print(name, "minor codec difference", float(delta.mean()))


def main(rgb, ann, events):
    f = ann / "00135.png"
    assert digest(f) == source["end_mask_sha256"]
    assert digest(events) == source["transformations_sha256"]
    final = np.asarray(Image.open(f))[622:1142, :626]
    births = {obj["obj_id"]: event["frameIdx"]
              for event in load(events) for obj in event["afterObjects"]
              if "piece" in obj["name"]}
    pins = load(ASSETS / "pins.json")
    assert len(births) == len(oracle) == 15
    for key, (x, y) in pins.items():
        idx = int(final[y, x])
        edges = np.pad(np.uint8(final == idx), 4)
        field = cv.distanceTransform(edges, cv.DIST_L2, 5)[4:-4, 4:-4]
        assert (y, x) == np.unravel_index(field.argmax(), field.shape)
        assert oracle[key] == dict(obj_id=idx-1, palette_index=idx,
                                    frame=births[idx-1], point=[x, y])
    maps = load(HERE / "stabilization.json")
    frames = []
    for k, mat in enumerate(maps):
        f = rgb / f"{k:05d}.jpg"
        assert digest(f) == source["photos"][f.name]
        roi = cv.imread(str(f))[622:1142, :626]
        image = cv.warpAffine(roi, np.array(mat), (626, 520),
                              borderMode=cv.BORDER_REFLECT101)
        if k in (0, 135):
            check_image("start.png" if k == 0 else "finish.png", image)
        frames.append(cv.cvtColor(image, cv.COLOR_BGR2GRAY))
    data = np.array(frames).reshape(136, -1)
    phases = np.arange(3)[None, :, None] * 2 * np.pi / 3
    cycles = np.arange(1, 8)[:, None, None]
    W = (1 + np.cos(phases - (2 * np.pi * np.arange(136) / 136) * cycles)) / 136
    coded = np.rint(256 * (W.reshape(-1, 136) @ data)).astype(np.uint16)
    for k, im in enumerate(coded.reshape(7, 3, 520, 626), 1):
        check_image(f"k{k}.png", im[::-1].transpose(1, 2, 0))
    print(len(frames), "photos,", len(pins), "object histories and all exposures verified")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
