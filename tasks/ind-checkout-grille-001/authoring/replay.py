"""Check the original Parquet shard against the task with pyarrow and OpenCV."""
from collections import defaultdict
import pyarrow.parquet as pq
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


def rows(path, wanted):
    data = {}
    classes = defaultdict(list)
    i = 0
    for batch in pq.ParquetFile(path).iter_batches(batch_size=10):
        for row in batch.to_pylist():
            objects = row["objects"]
            key = tuple(sorted(objects["category"]))
            classes[key].append(i)
            if i in wanted:
                buf = np.frombuffer(row["image"]["bytes"], np.uint8)
                data[i] = (cv.imdecode(buf, 1), objects)
            i += 1
    groups = [sorted(group) for k, group in classes.items()
              if len(k) >= 18 and len(group) == 3 and len(set(k)) >= 9 and 180 not in k]
    return data, sorted(groups)


def catalog(data, spec):
    sheet = np.full((296, 888, 3), 181, np.uint8)
    for j, (row, idx) in enumerate(spec["boxes"]):
        photo, objects = data[row]
        assert objects["category"][idx] == spec["category"]
        assert len(objects["category"]) < 16
        x, y, w, h = objects["bbox"][idx]
        x, y, X, Y = np.int32([x - 1, y - 1, x + w + 1, y + h + 1]).clip(0)
        crop = photo[y:Y, x:X]
        height, width = crop.shape[:2]
        s = 294 / max(height, width)
        W, H = round(width * s), round(height * s)
        yy, xx = (296 - H) // 2, j * 296 + (296 - W) // 2
        sheet[yy:yy+H, xx:xx+W] = cv.resize(crop, (W, H), interpolation=cv.INTER_AREA)
    return sheet


def main(path):
    assert digest(path) == source["sha256"]
    products, views = source["products"], source["views"]
    wanted = {q["row"] for q in views.values()}
    wanted.update(i for p in products.values() for i, _ in p["boxes"])
    data, groups = rows(path, wanted)
    grouped = defaultdict(list)
    categories = [products[k]["category"] for k in sorted(products)]
    assert categories == oracle["categories"]
    for key, p in products.items():
        check_image("catalog/" + key + ".jpg", catalog(data, p))
    for name, view in views.items():
        grouped[name.split("_")[0]].append(view["row"])
        im, obs = data[view["row"]]
        assert obs["category"] == oracle["views"][name]
        assert list(im.shape[1::-1]) == view["shape"]
        assert obs["bbox"] == [item["xywh"] for item in view["objects"]]
        assert obs["category"] == [products[item["id"]]["category"] for item in view["objects"]]
        photo = cv.resize(im, (896, 896), interpolation=cv.INTER_AREA)
        photo[np.arange(896) % 32 >= 10] = 49
        check_image("baskets/" + name + ".jpg", photo)
    assert sorted(sorted(g) for g in grouped.values()) == groups
    print(len(groups), "groups verified,", len(products), "catalog sheets")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
