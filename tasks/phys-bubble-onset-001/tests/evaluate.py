"""Offline scoring of the two onset measurements."""
import argparse
import json
from pathlib import Path


def unique(pairs):
    result = dict(pairs)
    if len(pairs) != len(result):
        raise ValueError("duplicate key")
    return result


def invalid(text):
    raise ValueError("non-finite value")


def judge(target, path):
    try:
        values = json.loads(path.read_text(encoding="utf-8"),
                            object_pairs_hook=unique, parse_constant=invalid)
        if type(values) is not dict or set(values) != {"x", "age"}:
            return 0, "keys"
        if not all(type(v) is int for v in values.values()):
            return 0, "value type"
        if not (0 <= values["x"] <= 351 and 1 <= values["age"] <= 35):
            return 0, "out of range"
        if abs(values["x"] - target["x"]) <= 5 and abs(values["age"] - target["age"]) <= 1:
            return 1, "within both tolerances"
        return 0, "outside tolerance"
    except (ValueError, OSError, RecursionError, OverflowError):
        return 0, "missing or malformed answer"


def main():
    parser = argparse.ArgumentParser()
    for field in ("gt", "pred", "report", "reward"):
        parser.add_argument("--" + field, type=Path, required=True)
    args = parser.parse_args()
    target = json.loads(args.gt.read_text(encoding="utf-8"))
    score, reason = judge(target, args.pred)
    args.reward.write_text(str(score) + "\n", encoding="ascii")
    args.report.write_text(json.dumps({"reward": score, "reason": reason}) + "\n",
                           encoding="utf-8")
    print("verdict", score, reason)


if __name__ == "__main__":
    main()
