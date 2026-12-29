"""Recompute the oracle from the independent annotation records."""
import json
import os
from pathlib import Path

ROOT = Path(os.getenv("VLE_WORKSPACE_DIR", "/workspace"))
HERE = Path(__file__).resolve().parent


def load(p):
    return json.loads(p.read_text(encoding="utf-8"))


def run():
    rec = load(HERE / "records.json")
    pins = load(ROOT / "pins.json")
    assert pins == {k: q["point"] for k, q in rec.items()}
    times = sorted(q["frame"] for q in rec.values())
    assert len(set(times)) == len(pins) == 15
    result = {name: 1 + times.index(rec[name]["frame"]) for name in pins}

    (ROOT / "answer.json").write_text(json.dumps(result) + "\n", encoding="utf-8")


if __name__ == "__main__":
    run()
