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
    squared = []
    for key, target in gold.items():
        point = pred[key]
        if type(point) is not list or len(point) != 3 or any(
            type(u) is not Decimal or abs(u) > 2000 for u in point
        ):
            return 0, {"status": "invalid coordinates"}
        squared.append(sum((u-v)**2 for u, v in zip(point, target)))
    ok = max(squared) <= 5**2 and sum(squared) <= len(squared)*2**2
    return int(ok), {"max": math.sqrt(max(squared)), "rms": math.sqrt(sum(squared)/len(squared))}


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
