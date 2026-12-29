"""Prediction from the prompt and non-image data alone. Run from the task root."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
A = ROOT / "environment" / "assets"


def load(filename):
    return json.loads((A / filename).read_text(encoding="utf-8"))


def run():
    import math
    # Use the anchors but assume a common horizontal axis and a typical diameter.
    data = load("board.json")
    result = {}
    for name, (tray, target, end) in data["moves"].items():
        items = data["anchors"][tray]
        x, y = items[target]
        sign = 1 if end == "tip" else -1
        result[name] = sorted([k for k, (u, v) in items.items() if k != target
                              and math.hypot(min(0, (u-x)*sign+100), v-y) <= 105])
    return result


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
