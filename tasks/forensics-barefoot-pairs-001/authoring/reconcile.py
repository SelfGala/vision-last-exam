"""Rebuild all trial selections, image arrays and labels from the CAD WALK archive."""
import hashlib
import io
import json
from pathlib import Path
import struct
import sys
from xml.etree import ElementTree
import zipfile

import cv2 as cv
import numpy as np

root = Path(__file__).resolve().parents[1]
source = json.loads((root / "authoring" / "source.json").read_text(encoding="utf-8"))
assets = root / "environment" / "assets"


def speeds(xml_book):
    with zipfile.ZipFile(io.BytesIO(xml_book)) as book:
        xml = ElementTree.fromstring(book.read("xl/worksheets/sheet1.xml"))
    values = {c.get("r"): c.findtext("{*}v") for c in xml.findall(".//{*}c")}
    assert [int(values["A"+str(i+3)]) for i in range(1, 25)] == list(range(1, 25))
    return {side: [float(values[col+str(i+3)]) for i in range(1, 25)]
            for side, col in [("L", "C"), ("R", "D")]}


def integrate(data):
    rows, cols, count = struct.unpack_from("<3h", data, 42)
    assert struct.unpack_from("<2h", data, 70) == (64, 64)
    values = np.frombuffer(data, "<f8", offset=352).reshape(count, cols, rows)
    measured = values.transpose(0, 2, 1)[:, ::-1, ::-1]
    padded = np.zeros((440, 44, 32), np.float32)
    r, c = (44-rows)//2, (32-cols)//2
    padded[:count, r:r+rows, c:c+cols] = np.maximum(measured, 0)
    pressure = padded.reshape(44, 10, 44, 32).mean(axis=1)
    return pressure


def render(pressure):
    normalized = np.rint(255 * pressure / pressure.max()).astype(np.uint8)
    sheet = normalized.reshape(4, 11, 44, 32).transpose(0, 2, 1, 3).reshape(176, 352)
    return np.repeat(np.repeat(sheet, 3, axis=0), 2, axis=1)


def verify(path):
    with path.open("rb") as f:
        assert hashlib.file_digest(f, "md5").hexdigest() == source["archive_md5"]
    banks = ("LA", "LB", "LF", "RA", "RB", "RF")
    owners = {bank: {} for bank in banks}
    peaks, means = {}, {}
    with zipfile.ZipFile(path) as archive:
        choices = {}
        for i in range(1, 56):
            p = f"C{i:02d}"
            ss = speeds(archive.read(f"HealthyControls/{p}/walking_speeds_{p}.xlsx"))
            for side, vals in ss.items():
                assert len(vals) == 24 and all(v > 0 for v in vals)
                slow = sorted(range(24), key=lambda k: (vals[k], k))[:2]
                fast = max(range(24), key=lambda k: vals[k])
                assert vals[fast] > vals[slow[1]]
                for suffix, trial in zip(("A", "B", "F"), slow+[fast]):
                    choices[p, side+suffix] = trial+1

        assert set(source["sheets"]) == {p.name for p in assets.glob("*.png")}
        for name, entry in source["sheets"].items():
            folder, person, original = entry["path"].split("/")
            bank, label = name[:2], name[:4]
            number = choices.pop((person, bank))
            foot = "left" if bank[0] == "L" else "right"
            assert folder == "HealthyControls" and original == f"{foot}_foot_trial_{number:02d}.nii"
            assert owners[bank].setdefault(person, label) == label
            data = archive.read(entry["path"])
            assert hashlib.sha256(data).hexdigest() == entry["sha256"]
            pressure = integrate(data)
            assert np.array_equal(render(pressure), cv.imread(str(assets/name), -1))
            peaks[label] = float(pressure.max())
            load = pressure.sum((1, 2))
            means[label] = float(load[load > 0].mean())
    assert not choices
    for bank in banks:
        assert set(owners[bank].values()) == {f"{bank}{i:02d}" for i in range(1, 56)}
    rebuilt = {label: [owners[k][person] for k in banks[1:]]
               for person, label in owners["LA"].items()}
    assert rebuilt == json.loads((root / "tests" / "gt.json").read_text(encoding="utf-8"))
    print("55 source folders, 2,640 speed readings, 330 pressure sheets and 275 links verified.")
    # Give a side-channel control the actual per-sheet scale. Rank only this scalar,
    # or the mean load over active bins computed directly from the source.
    for title, values in [("peak scale", peaks), ("mean load", means)]:
        ordered = [sorted(owners[b].values(), key=lambda k: (values[k], k)) for b in banks]
        groups = {a: row for a, *row in zip(*ordered)}
        correct = sum(groups[k] == v for k, v in rebuilt.items())
        links = sum(x == y for k, v in rebuilt.items() for x, y in zip(groups[k], v))
        print(f"Source {title} rank: {correct}/55 walkers, {links}/275 links.")


if __name__ == "__main__":
    verify(Path(sys.argv[1]))
