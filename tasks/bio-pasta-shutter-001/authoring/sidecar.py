"""Prediction from the prompt and non-image data alone. Run from the task root."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
A = ROOT / "environment" / "assets"


def load(filename):
    return json.loads((A / filename).read_text(encoding="utf-8"))


def run():
    pins = load("pins.json")
    # Try assigning the earliest releases to points farthest from the roller.
    ids = sorted(pins, key=lambda k: (-pins[k][1], pins[k][0]))
    return {k: i for i, k in enumerate(ids, 1)}


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
