"""Deterministic, binary scoring for a single UTF-8 JSON object."""
import json
import math
import os
from decimal import Decimal, localcontext
from pathlib import Path

HERE = Path(__file__).resolve().parent


def unique(items):
    result = {}
    for key, value in items:
        if not key or key != key.strip() or key in result:
            raise ValueError("Invalid object key")
        result[key] = value
    return result


def number(token):
    value = Decimal(token)
    if not value.is_finite():
        raise ValueError("Non-finite number")
    return value


def load(path):
    if path.stat().st_size > 8 * 1024 * 1024:
        raise ValueError("Excessive input")
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique,
                      parse_int=number, parse_float=number, parse_constant=number)


def compare(pred, gold):
    shells = 0
    faces = 0
    errors = []
    for key, target in gold.items():
        choice = pred[key]
        if (type(choice) is not list or len(choice) != 3 or type(choice[0]) is not str
            or type(choice[1]) is not Decimal or choice[1] not in (0, 1)
            or type(choice[2]) is not Decimal or not (0 <= choice[2] < 360)):
            return 0, {"status": "invalid placement"}
        shells += choice[0] == target[0]
        faces += choice[1] == target[1]
        if choice[:2] == target[:2]:
            delta = abs(choice[2] - target[2])
            errors.append(min(delta, 360 - delta))
    hits = sum(e <= 10 for e in errors)
    return int(hits == len(gold)), {"correct": hits, "total": len(gold),
        "shells": shells, "faces": faces, "shell_and_face": len(errors),
        "max_deg_on_matched": float(max(errors)) if errors else None}

def grade(path):
    pred = load(path)
    gold = load(HERE / "gt.json")
    if type(pred) is not dict or pred.keys() != gold.keys():
        return 0, {"status": "schema"}
    with localcontext() as ctx:
        ctx.prec = 180
        return compare(pred, gold)


def main():
    workspace = Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace"))
    directory = Path(os.environ.get("VLE_LOG_DIR", "/logs/verifier"))
    directory.mkdir(exist_ok=True, parents=True)
    try:
        reward, detail = grade(workspace / "answer.json")
    except Exception:
        reward, detail = 0, {"status": "missing or invalid answer"}
    (directory / "report.json").write_text(json.dumps(dict(reward=reward, **detail)) + "\n", encoding="utf-8")
    (directory / "reward.txt").write_text(str(reward) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
