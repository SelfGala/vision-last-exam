"""Rejoin the two PoPu sensors using archive identifiers and check every tile."""
import hashlib
import json
from pathlib import Path
import sys
import zipfile

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "solution"))
import compute

SOURCE = json.loads((ROOT / "authoring/source.json").read_text(encoding="utf-8"))
POSES = [side+str(n) for side in ("left", "right", "prone", "supine")
         for n in range(1, 8)]


def from_archive(folder):
    with (folder / SOURCE["file"]).open("rb") as stream:
        assert hashlib.file_digest(stream, "sha256").hexdigest() == SOURCE["archive_sha256"]
    upper = np.zeros((60, 28, 3, 10, 64, 27), dtype=np.int16)
    lower = np.zeros((60, 28, 3, 10, 12, 2), dtype=np.int16)
    valid = np.zeros((60, 28, 3, 10), dtype=bool)
    stamps, dropped = [], []
    with zipfile.ZipFile(folder / SOURCE["file"]) as archive:
        for who in range(1, 61):
            session = []
            for pos, pose in enumerate(POSES):
                for state in range(3):
                    label = f"{pose}_{state}"

                    def read(layer):
                        name = f"PoPu_data/{layer}_data/{who}/{label}.json"
                        rows = list(json.loads(archive.read(name))["snapshots"].values())
                        return [r["id"] for r in rows], [r[layer+"_readings"] for r in rows]

                    ids, a = read("tactilus")
                    other, b = read("sensomatt")
                    assert ids == other and len(ids) == len(set(ids)) == 10
                    session.append(ids)
                    for i, (u, d) in enumerate(zip(a, b)):
                        if (len(u), len(d)) != (1728, 72):
                            dropped.append([who, label, i, len(u), len(d)])
                            continue
                        index = who-1, pos, state, i
                        upper[index] = np.reshape(u, (64, 27))
                        lower[index] = np.reshape(d, (12, 6))[::-1, [0, 5]]
                        valid[index] = True
            stamps.append(session)
    assert hashlib.sha256(json.dumps(stamps).encode()).hexdigest() == SOURCE["paired_id_sha256"]
    assert sorted(dropped) == sorted(SOURCE["excluded_snapshots"])
    assert valid.sum() == 50396
    return upper, lower, valid


def arrange(arrays, window):
    a, b, ok = arrays
    counts = ok[:, :, :, window].sum(3)[..., None, None]
    means = [np.round(z[:, :, :, window].sum(3) / counts, 1) for z in (a, b)]
    people = SOURCE["upper_order"]
    assert sorted(people) == list(range(1, 61))
    poses = SOURCE["positions"]
    assert sorted(z["condition"] for z in poses.values()) == sorted(POSES)
    top, bottom, gt = [], [], {}
    for code in sorted(poses):
        spec = poses[code]
        pos = POSES.index(spec["condition"])
        order = spec["lower_order"]
        assert sorted(order) == sorted(people)
        top.append(means[0][np.array(people)-1, pos])
        bottom.append(means[1][np.array(order)-1, pos])
        for n, person in enumerate(people, 1):
            gt[f"U{code}_{n:02d}"] = f"D{code}_{order.index(person)+1:02d}"
    return np.stack(top), np.stack(bottom).reshape(28, 60, 3, 24), gt


def main(folder):
    data = from_archive(folder)
    top, bot, labels = arrange(data, slice(None))
    assert labels == json.loads((ROOT / "tests/gt.json").read_text(encoding="utf-8"))
    assets = ROOT / "environment/assets"
    for code in sorted(SOURCE["positions"]):
        slot = int(code) - 1
        u = compute.tiles(assets/f"U{code}.png", 64, 27)
        d = compute.tiles(assets/f"D{code}.png", 12, 6)
        assert np.array_equal(np.rint(top[slot]*500), u)
        assert not d[..., 1:-1].any()
        assert np.array_equal(np.rint((bot[slot]-475)*10), compute.sides(d))
    print("50,400 joins, 50,396 valid pairs, 56 images and 1,680 answers verified.")
    for name, window in [("first eight", slice(0, 8)), ("last eight", slice(2, 10))]:
        a, b, _ = arrange(data, window)
        pred = compute.as_answer(compute.match(a, b))
        print(name, sum(pred[k] == labels[k] for k in labels), "/", len(labels))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
