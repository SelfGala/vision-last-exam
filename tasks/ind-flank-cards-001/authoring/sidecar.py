"""Prediction from the prompt and non-image data alone. Run from the task root."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
A = ROOT / "environment" / "assets"


def load(filename):
    return json.loads((A / filename).read_text(encoding="utf-8"))


def run():
    data = load("trays.json")
    result = {}
    for tray, cards in data["cards"].items():
        specimens = sorted((key for key in data["specimens"] if key.startswith(tray)),
                           key=lambda k: (data["specimens"][k], k))
        assigned = sorted(cards, key=lambda k: (cards[k][0], cards[k][1]))
        result.update(zip(specimens, assigned))
    return result


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
