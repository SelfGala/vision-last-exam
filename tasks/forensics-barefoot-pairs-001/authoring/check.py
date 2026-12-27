"""Offline audit. Optionally supply the extracted HealthyControls directory."""
from pathlib import Path
import hashlib
import json
import struct
import sys

import cv2 as cv
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
ASSETS = ROOT / "environment/assets"
sys.path.insert(0, str(ROOT / "solution"))
from solver import solve


def load(path):
    return json.loads(path.read_text(encoding="utf8"))


def reconstruct(path, item):
    b = path.read_bytes()
    assert hashlib.sha256(b).hexdigest() == item["sha256"]
    assert struct.unpack_from("<i", b, 0)[0] == 348
    h, w, n = struct.unpack_from("<3h", b, 42)
    assert struct.unpack_from("<2h", b, 70) == (64, 64)
    assert struct.unpack_from("<f", b, 108)[0] == 352
    assert np.allclose(struct.unpack_from("<2f", b, 80), (7.62, 5.08))
    data = np.frombuffer(b, "<f8", offset=352).reshape(n, w, h)
    peak = data.max(axis=0).T[::-1, ::-1]
    tile = np.zeros((48, 36), dtype=np.uint16)
    i, j = (48 - h) // 2, (36 - w) // 2
    tile[i:i+h, j:j+w] = np.rint(65535 * peak / peak.max())
    return np.repeat(np.repeat(tile, 9, axis=0), 6, axis=1)


def main():
    names = load(HERE / "source.json")
    truth = load(ROOT / "tests/gt.json")
    by_record = {}
    for name, item in names.items():
        p = Path(item["path"])
        assert p.name == {"L": "left", "R": "right"}[name[0]] + "_foot_trial_01.nii"
        by_record.setdefault(p.parent.name, {})[name[0]] = name
        if len(sys.argv) == 2:
            source = Path(sys.argv[1]) / p.parent.name / p.name
            img = cv.imread(str(ASSETS / (name + ".png")), cv.IMREAD_UNCHANGED)
            assert np.array_equal(reconstruct(source, item), img), name
    assert sorted(by_record) == [f"C{i:02d}" for i in range(1, 19)]
    assert {v["L"]: v["R"] for v in by_record.values()} == truth
    for gamma, sigma in [(.25, 1.5), (.20, 1.), (.32, 2.)]:
        assert solve(ASSETS, gamma, sigma) == truth
    blind = load(HERE / "blind.json")
    assert set(blind) == set(truth) and set(blind.values()) == set(truth.values())
    assert sorted(k for k in truth if blind[k] != truth[k]) == ["L03", "L09", "L18"]
    print("Verified all 18 source pairs, three unique assignments and the blind trial.")
    if len(sys.argv) == 2:
        print("All 36 pressure maps match the original NIfTI arrays.")


if __name__ == "__main__":
    main()
