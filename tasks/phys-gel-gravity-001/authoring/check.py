"""Validate source pairing and sensitivity using only local files."""
from pathlib import Path
import hashlib
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
HERE = ROOT / "authoring"
ASSETS = ROOT / "environment/assets"
sys.path.insert(0, str(ROOT / "solution"))
from solver import solve

def load(file):
    return json.loads(file.read_text(encoding="utf-8"))

def check():
    expected = load(ROOT / "tests/gt.json")
    records = load(HERE / "source.json")["takes"]
    grouped = {}
    assert set(expected) == set(records)
    for key, row in records.items():
        g = row["metadata"]["g"]
        assert g in (0, 1)
        assert expected[key] == ("ground" if g else "flight")
        assert ("_1g_" if g else "_0g_") in row["file"]
        name = row["metadata"]["fluid_label"]
        assert row["metadata"]["extrusion_size_setting"] == "L0"
        assert row["metadata"]["extrusion_speed_setting"] == "Q1"
        grouped.setdefault(name, []).append(g)
    assert len(grouped) == 5 and all(sorted(v) == [0, 1] for v in grouped.values())
    files = {f.name: f for f in ASSETS.iterdir()}
    files["instruction.md"] = ROOT / "instruction.md"
    assert load(HERE / "inputs.json") == {
        name: hashlib.sha256(f.read_bytes()).hexdigest() for name, f in files.items()
    }
    assert all(solve(ASSETS, [t], False) == expected for t in (21, 24, 27, 30))
    blind = load(HERE / "blind.json")
    assert set(blind) == set(expected) and sorted(blind.values()) == sorted(expected.values())
    assert sum(blind[k] != expected[k] for k in expected) == 4
    print("10 shots, 5 paired formulations, 4 threshold checks, blind 6/10")

if __name__ == "__main__":
    check()
