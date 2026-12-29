"""Prediction from the prompt and non-image data alone. Run from the task root."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
A = ROOT / "environment" / "assets"


def load(filename):
    return json.loads((A / filename).read_text(encoding="utf-8"))


def run():
    takes = load("camera.json")["takes"]
    return {k + f"{i:03}": [0, 0, 1] for k, data in takes.items()
            for i in range(6, data["last"] + 1, 6)}


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
