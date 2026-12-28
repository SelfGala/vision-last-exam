"""Reproduce labels from recorded command positions. Optionally check the raw ZIP."""
from pathlib import Path
import hashlib
import io
import json
import sys
import zipfile

import cv2 as cv
import numpy as np

HERE = Path(__file__).resolve().parent
TASK = HERE.parent
ASSETS = TASK / "environment/assets"
sys.path.insert(0, str(TASK / "solution"))
from solver import solve


def read(file):
    return json.loads(file.read_text(encoding="utf-8"))


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def read_pose(z, name):
    csv = name.replace("rs_front_", "x_ref_").replace(".jpg", ".csv")
    xyz = np.loadtxt(io.BytesIO(z.read(csv)), delimiter=",", usecols=(0, 1, 2))
    i = int(np.argmin(xyz[:, 2]))
    return i, xyz[i] * 1000


def verify_zip(path, records):
    with zipfile.ZipFile(path) as z:
        for key, row in records.items():
            src = row["member"]
            image = z.read(src)
            assert digest(image) == row["sha256"]
            frame = cv.imdecode(np.frombuffer(image, np.uint8), cv.IMREAD_COLOR)
            assert np.array_equal(frame[146:222, 80:160], cv.imread(str(ASSETS / (key + ".png"))))
            n, point = read_pose(z, src)
            assert n == row["row"]
            assert np.allclose(point, row["xyz_mm"], atol=0.0001, rtol=0)
            # Each release image is the second attempt in its slot and command folder.
            folder = src.rsplit("/", 1)[0]
            attempts = [f for f in z.namelist()
                        if f.startswith(folder + "/rs_front_") and f.endswith(".jpg")]
            assert sorted(attempts, key=lambda s: s.split("JointImpedance_")[-1])[1] == src

        # Cross-check the labels across all repetitions in the two released slots.
        for slot in ("1", "3"):
            names = sorted(f for f in z.namelist() if f.startswith(f"kd-feb4/{slot}/")
                           and "/rs_front_" in f and f.endswith(".jpg"))
            assert len(names) == 75
            points = np.array([read_pose(z, f)[1][:2] for f in names])
            delta = points - np.median(points, axis=0)
            labels = [f.split("/")[2] for f in names]
            assert [command(d) for d in delta] == [
                "aligned" if label == "0" else label.upper() for label in labels]
            error = np.max(np.abs(delta - np.rint(delta)))
            print(f"Slot {slot}, {len(names)} poses, max component residual {error:.3f} mm")
    print("Reconstructed all 26 images and poses from the archive.")


def command(xy):
    x, y = np.rint(xy).astype(int)
    assert not (x and y) and max(abs(x), abs(y)) <= 3
    if x:
        return f"X{x:+d}"
    if y:
        return f"Y{y:+d}"
    return "aligned"


def main():
    records = read(HERE / "source.json")
    if len(sys.argv) == 2:
        verify_zip(Path(sys.argv[1]), records)
    for name, sha in read(HERE / "inputs.json").items():
        assert digest(((TASK if name == "instruction.md" else ASSETS) / name).read_bytes()) == sha
    assert len({r["member"] for r in records.values()}) == 26
    expected = read(TASK / "tests/gt.json")
    for slot, prefix in (("1", "Ref_"), ("3", "Shot")):
        batch = {k: row for k, row in records.items() if k.startswith(prefix)}
        assert len(batch) == 13
        # The balanced offset grid has zero componentwise median.
        points = np.array([row["xyz_mm"][:2] for row in batch.values()])
        center = np.median(points, axis=0)
        for name, row in batch.items():
            parts = row["member"].split("/")
            assert parts[1] == slot
            folder_label = "aligned" if parts[2] == "0" else parts[2].upper()
            delta = np.array(row["xyz_mm"][:2]) - center
            visual_key = name[4:] if prefix == "Ref_" else expected[name]
            assert command(delta) == folder_label == visual_key
    assert solve(ASSETS) == expected
    for width in (3, 5, 8, 10):
        assert solve(ASSETS, width) == expected
    assert solve(ASSETS, 0, True) == expected
    # Show the effect of suppressing both the color and part of the crop.
    altered = solve(ASSETS, 5, True)
    assert sorted(k for k in expected if expected[k] != altered[k]) == ["Shot01", "Shot02"]
    blind = read(HERE / "blind.json")
    assert sorted(blind.values()) == sorted(expected.values())
    assert sum(blind[k] == v for k, v in expected.items()) == 9
    print("Labels agree with both pose traces and folders. Six visual settings pass.")
    print("Grayscale plus a five-column trim exchanges the two closest shots.")


if __name__ == "__main__":
    main()
