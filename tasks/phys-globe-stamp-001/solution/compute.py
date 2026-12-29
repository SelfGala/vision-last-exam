"""Rotate a material point from the opening pose using the recorded mount and joint."""
import json
import os
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation


def compute(source):
    result = {}
    axis = np.asarray(source["axis"])
    for take, records in source["takes"].items():
        opening, *queries = records
        initial = Rotation.from_quat(opening["mount_in_camera"])
        radial = initial.inv().apply([0., 0., 1.])
        for row in queries:
            spin = Rotation.from_rotvec(axis * (row["joint_rad"] - opening["joint_rad"]))
            current = Rotation.from_quat(row["mount_in_camera"])
            result[row["key"]] = current.apply(spin.apply(radial)).round(10).tolist()
    return result


if __name__ == "__main__":
    root = Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace"))
    rec = json.loads(Path(__file__).with_name("records.json").read_text())
    (root / "answer.json").write_text(json.dumps(compute(rec)) + "\n", encoding="utf-8")
