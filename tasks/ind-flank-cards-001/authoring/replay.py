"""Verify source records. Supply the directory with the two original Zenodo files."""
import csv
import itertools
import zipfile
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


def trace(im):
    b, g, r = cv.split(im.astype(np.int32))
    mask = (g > 115) & (g - r > 42) & (g - b > 42)
    _, labels, boxes, _ = cv.connectedComponentsWithStats(mask.astype(np.uint8))
    keep = np.zeros(im.shape[:2], np.uint8)
    for i, (x, y, w, h, _) in enumerate(boxes[1:], 1):
        if x >= 1230 and x + w > 1450 and (w > 55 or h > 45 or (x > 1500 and h > 24)):
            keep[labels == i] = 255
    return keep[:650, 1230:1920]


def main(folder):
    archive = folder / "images.zip"
    table = folder / "Measurements and classification.csv"
    assert digest(archive) == source["source_archive"]
    assert digest(table) == source["measurements"]
    trays = load(ASSETS / "trays.json")
    for deck in trays["cards"].values():
        for (v0, a0), (v1, a1) in itertools.combinations(deck.values(), 2):
            assert abs(v0 - v1) >= 20 or abs(a0 - a1) >= 17
    with zipfile.ZipFile(archive) as z, table.open(encoding="utf-8-sig") as file:
        rows = csv.reader(file, delimiter=";")
        next(rows)
        dims = {}
        for row in rows:
            if not row:
                continue
            key, vb, area, _, _ = row
            if all(f"{key} ({i}).jpg" in z.namelist() for i in [1, 2, 3]):
                dims[key] = [round(float(v.replace(",", ".")) * 100) for v in (vb, area)]
        assert set(dims) == {d["insert"] for d in source["records"].values()}
        for name, spec in source["records"].items():
            key = spec["insert"]
            assert dims[key] == [spec["max_width_001mm"], spec["area_001mm2"]]
            is_ref = name in trays["examples"]
            if is_ref:
                assert trays["examples"][name] == [spec["scale"], *dims[key]]
            else:
                assert trays["specimens"][name] == spec["scale"]
                assert oracle[name] == dims[key]
            images = []
            for f in spec["files"]:
                assert f["name"].startswith(key + " (")
                buf = z.read(f["name"])
                assert hashlib.sha256(buf).hexdigest() == f["sha256"]
                images.append(cv.imdecode(np.frombuffer(buf, np.uint8), 1))
            b, g, r = cv.split(images[0].astype(np.int16))
            assert not np.any((g > 130) & (g - b > 52) & (g - r > 52))
            crop = images[0][:650, 1230:1920].copy()
            place = "examples/" if is_ref else "specimens/"
            check_image(place + name + ".jpg", crop, 96)
            roi = trace(images[1]) | trace(images[2])
            assert np.array_equal(roi, cv.imread(str(HERE / "marks" / (name + ".png")), 0))
            if is_ref:
                crop[roi > 0] = (10, 238, 12)
                check_image(place + name + "_trace.png", crop)
        print(len(dims), "complete triplets checked against the measurement table")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
