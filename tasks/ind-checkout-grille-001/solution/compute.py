"""Recompute the oracle from the independent annotation records."""
from collections import Counter
import json
import os
from pathlib import Path

ROOT = Path(os.getenv("VLE_WORKSPACE_DIR", "/workspace"))
HERE = Path(__file__).resolve().parent


def load(p):
    return json.loads(p.read_text(encoding="utf-8"))


def run():
    rec = load(HERE / "records.json")
    sku = rec["categories"]
    result = {}
    for name, classes in rec["views"].items():
        key = name.split("_")[0]
        assert (ROOT / "baskets" / (name + ".jpg")).is_file()
        tally = Counter(classes)
        line = [tally[x] for x in sku]
        assert sum(line) == len(classes)
        assert line == result.setdefault(key, line)
    assert len(result) == 29

    (ROOT / "answer.json").write_text(json.dumps(result) + "\n", encoding="utf-8")


if __name__ == "__main__":
    run()
