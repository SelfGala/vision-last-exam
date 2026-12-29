"""Prediction from the prompt and non-image data alone. Run from the task root."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
A = ROOT / "environment" / "assets"


def load(filename):
    return json.loads((A / filename).read_text(encoding="utf-8"))


def run():
    # All three images of each basket have the same dimensions. There is no order file.
    return {f"B{i:02}": [1]*29 for i in range(1, 30)}


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
