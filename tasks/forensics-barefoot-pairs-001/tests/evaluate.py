"""Offline all-or-nothing scoring of a six-set exact cover."""

import argparse
import json
from pathlib import Path


def unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate key")
    return result


def invalid(_):
    raise ValueError("non-finite value")


def judge(key, submission):
    try:
        obj = json.loads(
            submission.read_text(encoding="utf-8"),
            object_pairs_hook=unique,
            parse_constant=invalid,
        )
        if type(obj) is not dict or set(obj) != set(key):
            return 0, "keys"
        if not all(type(row) is list and len(row) == 5 and
                   all(type(v) is str for v in row) for row in obj.values()):
            return 0, "each value must be a five-ID array"
        for column in range(5):
            expected = {row[column] for row in key.values()}
            if {row[column] for row in obj.values()} != expected:
                return 0, "wrong bank, unknown or repeated ID"
        return (1, "correct") if obj == key else (0, "different assignment")
    except (ValueError, OSError, RecursionError, OverflowError):
        return 0, "missing or malformed answer"


def main():
    parser = argparse.ArgumentParser()
    for name in ("gt", "pred", "report", "reward"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    key = json.loads(args.gt.read_text(encoding="utf-8"), object_pairs_hook=unique)
    score, reason = judge(key, args.pred)
    args.reward.write_text(str(score) + "\n", encoding="ascii")
    report = {"reward": score, "reason": reason}
    args.report.write_text(json.dumps(report) + "\n", encoding="utf-8")
    print("verdict", score, reason)


if __name__ == "__main__":
    main()
