"""Verify against an extracted Stacks-2D-Real directory."""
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


root = Path(sys.argv[1])
ann = root / "visible_count_2d.json"
assert digest(ann) == source["ground_truth_sha256"]
visible = load(ann)
log = load(ASSETS / "log.json")
batches = log["batches"]
assert set(oracle["members"]) == set(batches)
assert set(log["views"]) == set(source["source"]) == set(oracle["taps"])
margins = []
for key, row in source["source"].items():
    file = root / "images" / row["file"]
    assert digest(file) == row["sha256"]
    im = cv.imread(str(file))
    x, y = row["offset"]
    w, h = row["size"]
    check_image(key + ".png", im[y:y+h, x:x+w])
    p = np.rint(visible[file.stem]["points"]).astype(int) - [x, y]
    assert p.tolist() == oracle["taps"][key]
    view = log["views"][key]
    assert view["examples"] == p[row["examples"]].tolist()
    pair = np.linalg.norm(p[:, None] - p[None, :], axis=2)
    np.fill_diagonal(pair, np.inf)
    nn = pair.min(1)
    pitch = float(np.median(nn))
    assert round(pitch, 2) == view["pitch"]
    accepted = sorted(sorted(group) for group in row["accepted"])
    observed = []
    used = set(row["examples"])
    for name, b in batches.items():
        if b["photo"] != key:
            continue
        idx = oracle["members"][name]
        assert len(set(idx)) == 3 and not used.intersection(idx)
        assert min(nn[idx]) >= 0.95 * pitch
        used.update(idx)
        observed.append(sorted(idx))
        assert b["x"] == p[idx, 0].tolist()
        assert sorted(b["y"]) == sorted(p[idx, 1])
        for i in idx:
            for j in idx:
                if i == j:
                    continue
                distance = np.linalg.norm(p - [p[i, 0], p[j, 1]], axis=1)
                k = distance.argmin()
                assert distance[k] >= 0.60 * max(pitch, nn[k])
                margins.append(distance[k] / view["pitch"])
    assert accepted == sorted(observed)
assert min(margins) >= 0.60
print(len(batches), "batches,", len(margins), "crossings, min separation in pitch units", min(margins))
