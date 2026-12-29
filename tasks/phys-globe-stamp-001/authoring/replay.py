"""Regenerate the stamped point and every released image from original RBO takes."""
import hashlib
import json
import random
import sys
import tarfile
import xml.etree.ElementTree as ET
from pathlib import Path

import cv2 as cv
import numpy as np

from poses import Capture, Rot

HERE = Path(__file__).resolve().parent
TASK = HERE.parent


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(2**20), b""):
            h.update(chunk)
    return h.hexdigest()


def selected(n):
    return range(3, n-3, 2)


def derive(capture, label, axis):
    ids = list(selected(len(capture.stamps)))
    keep = ids[::6]
    time = capture.stamps[keep]
    mount = capture.orientation(time, capture.stand)
    theta = np.interp(time, *capture.joints)
    keys = [f"{label}{j*6:03}" for j in range(len(keep))]
    records = [dict(key=k, frame=idx, stamp=float(t), mount_in_camera=r.as_quat().tolist(),
                    joint_rad=float(a)) for k, idx, t, r, a in zip(keys, keep, time, mount, theta)]
    # Signed spin about the lower pole, expressed in camera coordinates at each exposure.
    relative = mount * Rot.from_rotvec((theta - theta[0])[:,None] * axis) * mount[0].inv()
    normals = relative.apply([0., 0., 1.])
    raw = capture.orientation(time)
    witness = (raw * raw[0].inv()).apply([0., 0., 1.])
    def angular(a, b):
        return np.degrees(np.arccos(np.clip((a*b).sum(axis=1), -1, 1)))
    delta = angular(normals, witness)
    offset = []
    for dt in (-.0167, .0167):
        times = time + dt
        pose = capture.orientation(times, capture.stand)
        angle = np.interp(times, *capture.joints)
        R = pose * Rot.from_rotvec((angle-angle[0])[:, None]*axis) * pose[0].inv()
        offset.append(angular(normals, R.apply([0., 0., 1.])))
    metrics = dict(raw_delta_deg=delta[1:].round(5).tolist(),
                   half_frame_deg=np.max(offset, axis=0)[1:].round(5).tolist())
    # Hold the base at its opening orientation, retaining the measured signed spin.
    fixed = mount[0] * Rot.from_rotvec((theta-theta[0])[:, None]*axis) * mount[0].inv()
    metrics["fixed_base_error_deg"] = angular(normals, fixed.apply([0., 0., 1.]))[1:].round(5).tolist()
    metrics["mount_turn_deg"] = np.degrees((mount * mount[0].inv()).magnitude())[1:].round(5).tolist()
    metrics["joint_change_deg"] = np.degrees(theta-theta[0])[1:].round(5).tolist()
    prior = dict(lower_pole=mount[0].apply(axis).round(3).tolist(),
                 table_up=(capture.pose[capture.camera](time[0])*capture.optical).inv().apply(
                     [0., 0., 1.]).round(3).tolist())
    return records, {k: v.round(10).tolist() for k,v in zip(keys[1:],normals[1:])}, prior, metrics


def main(folder):
    source = load(HERE / "source.json")
    data = load(TASK / "solution" / "records.json")
    manifest = load(HERE / "manifest.json")
    gt = load(TASK / "tests" / "gt.json")
    rig = load(TASK / "environment" / "assets" / "camera.json")
    archive = folder / "globe.tar.gz"
    assert digest(archive) == source["geometry"]
    with tarfile.open(archive) as tar:
        tree = ET.fromstring(tar.extractfile("globe/configuration_2017-06-01/globe.urdf").read())
    axis = np.fromstring(tree.find("joint/axis").get("xyz"), sep=" ")
    assert np.allclose(axis, data["axis"])
    selection = load(HERE / "selection.json")
    rng = random.Random(selection["seed"])
    rebuilt, metrics, keys = {}, {}, {}
    exact = 0
    assets = TASK / "environment" / "assets"
    hashes = {p.relative_to(assets).as_posix(): digest(p) for p in assets.rglob("*") if p.is_file()}
    hashes["instruction.md"] = digest(TASK / "instruction.md")
    assert hashes == manifest
    for label, entry in source["takes"].items():
        file = folder / entry["archive"]
        assert digest(file) == entry["sha256"]
        raw, png = {}, {}
        with tarfile.open(file, "r|gz") as tar:
            for item in tar:
                name = Path(item.name).name
                if item.isfile() and name in ("tf.csv", "globe_joint_states.csv", "camera_rgb_camera_info.csv"):
                    raw[name] = tar.extractfile(item).read()
                if item.isfile() and "/camera_rgb/" in item.name and name.endswith(".png"):
                    idx = int(name.split("-")[0])
                    png[idx] = (name, tar.extractfile(item).read())
        c = Capture(raw)
        assert len(png) == len(c.stamps)
        records, gold, prior, stats = derive(c, label, axis)
        assert prior == rig["takes"][label]
        assert np.allclose(c.K, rig["K"]) and np.allclose(c.D, rig["distortion"])
        opening, *queries = records
        rng.shuffle(queries)
        saved = data["takes"][label]
        for j, (rec, old) in enumerate(zip([opening] + queries, saved, strict=True)):
            key = f"{label}{j:02d}" if j else f"{label}_start"
            idx = rec["frame"]
            keys[key] = rec["key"]
            assert key == old["key"] and idx == old["frame"]
            assert rec["stamp"] == old["stamp"] and abs(rec["joint_rad"] - old["joint_rad"]) < 1e-7
            assert abs(np.dot(rec["mount_in_camera"], old["mount_in_camera"])) > .999999
            if j:
                rebuilt[key] = gold[rec["key"]]
                pos = int(rec["key"][1:]) // 6 - 1
                metrics[key] = {field: values[pos] for field, values in stats.items()}
            name, buf = png[idx]
            assert abs(float(Path(name).stem.split("-")[-1]) - c.stamps[idx]) <= .000501
            rgb = cv.imdecode(np.frombuffer(buf, np.uint8), cv.IMREAD_COLOR)[48:420]
            encoded = cv.imencode(".jpg", rgb, [cv.IMWRITE_JPEG_QUALITY, 90])[1]
            out = f"{label}/{key}.jpg"
            if hashlib.sha256(encoded).hexdigest() == manifest[out]:
                exact += 1
            else:
                # libjpeg builds can differ in the last few intensity levels.
                actual = cv.imread(str(assets / out))
                diff = np.abs(actual.astype(float)-cv.imdecode(encoded, 1))
                assert diff.mean() < .02 and diff.max() <= 3
    assert keys == selection["old_frame"]
    reported = load(HERE / "timing.json")
    assert set(rebuilt) == set(gt) == set(reported)
    for key in gt:
        assert np.allclose(rebuilt[key], gt[key], atol=1e-8, rtol=0)
        assert metrics[key].keys() == reported[key].keys()
        for field, v in metrics[key].items():
            assert abs(v-reported[key][field]) <= 1.01e-5
    print(len(gt), "directions, three takes and", len(keys), "images verified.", exact, "byte matches.")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
