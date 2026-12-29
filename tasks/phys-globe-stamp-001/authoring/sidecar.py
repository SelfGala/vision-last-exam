"""Zero-motion predictions using just the prompt, or the prompt and camera calibration."""
import argparse
import json
import math
from pathlib import Path

COUNTS = {"A": 23, "B": 20, "C": 15}


def run(camera_path=None):
    if camera_path is not None:
        data = json.loads(camera_path.read_text(encoding="utf-8"))
        assert set(data) == {"K", "distortion", "takes"}
        assert len(data["K"]) == 3 and all(len(row) == 3 for row in data["K"])
        assert len(data["distortion"]) == 5
        assert set(data["takes"]) == set(COUNTS)
        for group in data["takes"].values():
            assert set(group) == {"lower_pole", "table_up"}
            assert all(len(v) == 3 and abs(math.hypot(*v)-1) < .002 for v in group.values())
        # Both axes are specified at the start. The file has no query-specific angles.
    return {f"{k}{i:02d}": [0, 0, 1] for k, n in COUNTS.items() for i in range(1, n+1)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--camera", type=Path)
    args = parser.parse_args()
    args.output.write_text(json.dumps(run(args.camera), indent=2)+"\n", encoding="utf-8")
