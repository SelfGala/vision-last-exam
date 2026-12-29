"""Rebuild every labelled input from the source archive specified in the README."""
import hashlib
import json
import sys
import zipfile
from pathlib import Path

import cv2 as cv
import numpy as np

root = Path(__file__).resolve().parents[1]
assets = root / "environment" / "assets"
source = json.loads((root / "authoring" / "source.json").read_text(encoding="utf-8"))
gold = json.loads((root / "tests" / "gt.json").read_text(encoding="utf-8"))
original = Path(sys.argv[1])
cv.setNumThreads(1)


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()

assert digest(original) == source["sha256"]
reg = json.loads((assets / "indexes.json").read_text(encoding="utf-8"))
assert reg["slots"]==399 and len(reg["queries"])==392 and len(reg["calibration"])==7
fields = source["fields"]
positions = {}
with zipfile.ZipFile(original) as archive:
    ordered = sorted(archive.namelist())
    assert len(ordered)==400 and ordered[-1].endswith("/360.00_degrees.tiff")
    for name, spec in fields.items():
        path = spec["path"]
        angle = float(Path(path).name.split("_")[0])
        assert angle == spec["angle"]
        assert angle < 360 and path not in positions
        positions[path] = name
        raw = archive.read(path)
        assert hashlib.sha256(raw).hexdigest() == spec["sha256"]
        image = cv.imdecode(np.frombuffer(raw, np.uint8), cv.IMREAD_COLOR)
        assert image.shape == (2128,2600,3)
        x, y = spec["raw_x"], spec["raw_y"]
        assert 280<=y<=920 and x==1072+round((y-600)*np.tan(np.deg2rad(source["axis_deg"])))
        crop = cv.resize(image[y:y+448, x:x+576], (144,112), interpolation=cv.INTER_AREA)
        assert np.array_equal(crop, cv.imread(str(assets / "views" / (name+".png"))))
assert sorted(positions)==ordered[:-1]
for slot, path in enumerate(ordered[:-1]):
    name = positions[path]
    angle = float(Path(path).name.split("_")[0])
    assert abs(angle-360*slot/399)<.00501
    if slot%57 == 0:
        assert reg["calibration"][name]==angle and name not in gold
    else:
        assert name in reg["queries"] and gold[name]==angle
assert set(reg["queries"])==set(gold)
print("399 original TIFFs and colour crops, 7 anchors and 392 nominal angles verified.")
