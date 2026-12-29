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
    log = load(ROOT / "log.json")
    result = {}
    for label, row in log["batches"].items():
        points = set(map(tuple, rec["taps"][row["photo"]]))
        matched = []
        for x in row["x"]:
            hits = [i for i, y in enumerate(row["y"], 1) if (x, y) in points]
            assert len(hits) == 1
            matched.append(hits[0])
        assert sorted(matched) == [1, 2, 3]
        result[label] = matched

    (ROOT / "answer.json").write_text(json.dumps(result) + "\n", encoding="utf-8")


if __name__ == "__main__":
    run()
