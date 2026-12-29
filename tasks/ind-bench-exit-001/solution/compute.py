"""Recompute the oracle from the independent annotation records."""
import json
import os
from geometry import evaluate
from pathlib import Path

ROOT = Path(os.getenv("VLE_WORKSPACE_DIR", "/workspace"))
HERE = Path(__file__).resolve().parent


def load(p):
    return json.loads(p.read_text(encoding="utf-8"))


def run():
    rec = load(HERE / "records.json")
    data = load(ROOT / "board.json")
    result = {}
    for key, (tray, target, side) in data["moves"].items():
        hits, margin = evaluate(rec[tray], target, side, data["gauges"])
        assert margin > 0
        result[key] = hits

    (ROOT / "answer.json").write_text(json.dumps(result) + "\n", encoding="utf-8")


if __name__ == "__main__":
    run()
