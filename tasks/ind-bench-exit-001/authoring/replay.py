"""Rebuild the photographs and verify all poses and selectable pulls from the MVTec archive."""
import tarfile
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


sys.path.insert(0, str(TASK / "solution"))
from geometry import evaluate

board = load(ASSETS / "board.json")
catalog = board["gauges"]


def records(tag, data):
    assert hashlib.sha256(data).hexdigest() == source[tag]
    dataset = json.loads(data)
    files = {a["id"]: a["file_name"] for a in dataset["images"]}
    return {a["id"]: (files[a["image_id"]], a) for a in dataset["annotations"]}


def archive_files(archive):
    assert digest(archive) == source["archive"]
    wanted = {x["file"] for x in list(source["reference"].values()) + list(source["scenes"].values())}
    wanted.update({"mvtec_screws_train.json", "mvtec_screws_test.json"})
    result = {}
    with tarfile.open(archive, "r|gz") as f:
        for rec in f:
            name = Path(rec.name).name
            if rec.isfile() and name in wanted:
                assert name not in result
                result[name] = f.extractfile(rec).read()
    assert set(result) == wanted
    return result


def recover(path):
    raw = archive_files(path)
    train = records("train", raw["mvtec_screws_train.json"])
    test = records("test", raw["mvtec_screws_test.json"])

    def image(name):
        return cv.imdecode(np.frombuffer(raw[name], np.uint8), cv.IMREAD_COLOR)

    for key, ref in source["reference"].items():
        category = int(key[1:])
        pool = [v["bbox"][2:4] for _, v in train.values() if v["category_id"] == category]
        length, width = 5*np.rint(np.median(pool, axis=0)/5)
        if length < 120 or category in (7, 9, 10, 11):
            length = width = max(length, width)
        assert [length, width] == catalog[key]
        name, annotation = train[ref["index"]]
        assert name == ref["file"] and annotation["category_id"] == category
        y, x, l, w, angle = annotation["bbox"]
        cols, rows = round(l)+16, round(w)+16
        m = cv.getRotationMatrix2D((x-.5, y-.5), -np.degrees(angle), 1.)
        m[:, 2] += [cols/2-x, rows/2-y]
        check_image("catalog/" + key + ".png", cv.warpAffine(image(name), m, (cols, rows)))

    name_map = {v["file"]: t for t, v in source["scenes"].items()}
    assert len(name_map) == len(source["scenes"])
    for tray, ref in source["scenes"].items():
        im = cv.resize(image(ref["file"]), (1280, 960), interpolation=cv.INTER_AREA)
        check_image("trays/" + tray + ".jpg", im, 87)
        assert set(ref["indices"].values()) == {i for i, (n, _) in test.items() if n == ref["file"]}
        for key, i in ref["indices"].items():
            name, annotation = test[i]
            assert name == ref["file"]
            y, x, _, _, phi = annotation["bbox"]
            family = "K%02d" % annotation["category_id"]
            assert [x, y, phi, family] == oracle[tray][key]
            assert (32*np.rint(np.array([x, y])/32)).tolist() == board["anchors"][tray][key]

    # Independently enumerate the full test split, including excluded trays.
    expected = set()
    for name in {n for n, _ in test.values()}:
        poses = {}
        for i, (n, v) in test.items():
            if n == name:
                y, x, _, _, phi = v["bbox"]
                poses[i] = [x, y, phi, "K%02d" % v["category_id"]]
        for i, (_, _, _, family) in poses.items():
            if int(family[1:]) not in {1, 2, 3, 4, 5, 6, 8}:
                continue
            for side in ("tip", "head"):
                if evaluate(poses, i, side, catalog)[1] > 0:
                    expected.add((name, i, side))
    observed = set()
    margins = {}
    for key, (tray, item, side) in board["moves"].items():
        ref = source["scenes"][tray]
        observed.add((ref["file"], ref["indices"][item], side))
        margins[key] = round(evaluate(oracle[tray], item, side, catalog)[1], 6)
    assert margins == load(HERE / "bounds.json")
    assert observed == expected and len(expected) == len(board["moves"])
    print(len(name_map), "trays,", len(observed), "robust moves, minimum surplus", min(margins.values()))


if __name__ == "__main__":
    recover(Path(sys.argv[1]))
