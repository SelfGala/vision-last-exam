"""Check pair identity, released file hashes, labels and the offline solution."""
from collections import defaultdict
from pathlib import Path
import hashlib
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
HERE = ROOT / "authoring"
ASSETS = ROOT / "environment/assets"
sys.path.insert(0, str(ROOT / "solution"))
from solver import solve, bands, metrics
import cv2 as cv


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def check():
    key = load(ROOT / "tests/gt.json")
    records = load(HERE / "source.json")["takes"]
    setups = load(ASSETS / "setups.json")
    assert set(key) == set(records) == {f"P{i:02}" for i in range(1, 45)}
    assert sum(len(group["images"]) for group in setups.values()) == len(key)
    assert len(set(r["frame_pixel_sha256"] for r in records.values())) == len(key)
    band = {}
    for tag, group in setups.items():
        values = {}
        for p in group["images"]:
            image = cv.imread(str(ASSETS / (p + ".png")), cv.IMREAD_GRAYSCALE)
            values[p] = metrics(image, group["bottom"])
        for n, members in enumerate(bands(values)):
            for label in members:
                band[label] = (tag, n)
    paired = defaultdict(list)
    for label, row in records.items():
        meta = dict(row["metadata"])
        g = meta.pop("g")
        assert g in (0, 1) and key[label] == ("ground" if g else "flight")
        tag = f"_{g}g_"
        assert tag in row["file"]
        assert row["bytes"] * row["sample_percent"] // 100 <= row["cluster"] < row["bytes"]
        suffix = row["file"].split("_")[-1].split(".")[0]
        setup = {"c2E": "A", "c2W": "B", "c3E": "C", "c3W": "D"}[suffix[:2]+suffix[-1]]
        assert label in setups[setup]["images"]
        pair = row["file"].replace(tag, "_")
        assert row["sample_percent"] == (24 if setup == "A" or pair == "c1_L3_Q1_c3d5E.mkv" else 50)
        paired[pair].append((g, meta, band[label]))
    assert len(paired) == 22
    for pair in paired.values():
        (g1, a, size_a), (g2, b, size_b) = sorted(pair, key=lambda row: row[0])
        assert (g1, g2) == (0, 1) and a == b and size_a == size_b
    files = {f.name: f for f in ASSETS.iterdir()}
    files["instruction.md"] = ROOT / "instruction.md"
    assert load(HERE / "inputs.json") == {
        name: hashlib.sha256(f.read_bytes()).hexdigest() for name, f in files.items()
    }
    assert solve(ASSETS) == key
    print("44 records, 22 matched settings, 46 input hashes, 44/44 reference")
    for file in ("blind.json", "blind_repeat.json", "text_only.json"):
        result = load(HERE / file)
        assert set(result) == set(key) and sorted(result.values()) == sorted(key.values())
        print(file, sum(result[k] == key[k] for k in key), "of", len(key))


if __name__ == "__main__":
    check()
