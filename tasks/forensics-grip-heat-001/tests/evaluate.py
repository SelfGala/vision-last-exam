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
    if gold["set"] != pred["set"]:
        return 0, {"status":"wrong set"}
    dd = []
    for name,target in gold.items():
        if name == "set":
            continue
        pos = pred[name]
        if type(pos) is not list or len(pos) != 5:
            return 0, {"status":"missing fingertips"}
        for vector, truth in zip(pos,target):
            if type(vector) is not list or len(vector)!=3 or any(type(v) is not Decimal or abs(v)>300 for v in vector):
                return 0, {"status":"invalid 3D point"}
            dd.append(sum((s-t)**2 for s,t in zip(vector,truth)))
    ok = max(dd) <= 20**2 and sum(dd) <= len(dd)*12**2
    return int(ok), {"correct_set":True,"max":math.sqrt(max(dd)), "rms":math.sqrt(sum(dd)/len(dd))}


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
