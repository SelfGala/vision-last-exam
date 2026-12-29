"""Prediction from the prompt and non-image data alone. Run from the task root."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
A = ROOT / "environment" / "assets"


def load(filename):
    return json.loads((A / filename).read_text(encoding="utf-8"))


def run():
    import math
    # A centred, half-full rectangular packing model at one nominal body height.
    result = {}
    for key, (azimuth, offset) in load("rig.json")["mounts"].items():
        depth = 51 - math.sqrt(27**2 - max(0, abs(offset)-4)**2)
        result[key] = [math.degrees(math.atan2(25, depth)), depth]
    return result


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
