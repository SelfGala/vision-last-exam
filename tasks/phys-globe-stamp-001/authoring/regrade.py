"""Regrade the submitted evidence without editing any task input."""
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
TASK = HERE.parent


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def load(p):
    return json.loads(p.read_text(encoding="utf-8"))


def check_bound():
    # Targets inside one five-degree cap are pairwise at most ten degrees apart.
    gold = load(TASK / "tests/gt.json")
    checks = load(HERE / "nonvisual.json")["upper_bound_for_one_direction_per_take"]

    def error(a, b):
        c = sum(x*y for x, y in zip(a, b))/(math.hypot(*a)*math.hypot(*b))
        return math.degrees(math.acos(min(1., max(-1., c))))

    for take in "ABC":
        group = [v for k, v in gold.items() if k.startswith(take)]
        matrix = [[error(a, b) for b in group] for a in group]
        limit = max(sum(v <= 10 for v in row) for row in matrix)
        assert checks[take] == dict(total=len(group),
                                    zero_motion=sum(error(a, [0, 0, 1]) <= 5. for a in group),
                                    max_neighbours_within_10_deg_including_self=limit,
                                    diameter_deg=round(max(map(max, matrix)), 3))


def run():
    check_bound()
    assets = TASK / "environment" / "assets"
    files = {"instruction.md": digest(TASK / "instruction.md")}
    files.update({p.relative_to(assets).as_posix(): digest(p)
                  for p in assets.rglob("*") if p.is_file()})
    assert files == load(HERE / "manifest.json")
    logs = load(HERE / "runs.json")
    visual = logs["visual"]
    assert digest(HERE / "manifest.json") == visual["manifest_sha256"]
    assert digest(TASK / "tests" / "gt.json") == visual["gt_sha256"]
    evaluator = TASK / "tests" / "evaluate.py"
    assert digest(evaluator) == visual["evaluator_sha256"]
    for kind, trial in logs.items():
        answer = HERE / trial["answer_file"]
        assert digest(answer) == trial["answer_sha256"]
        with tempfile.TemporaryDirectory() as raw:
            temp = Path(raw)
            (temp / "answer.json").write_bytes(answer.read_bytes())
            env = dict(os.environ, VLE_WORKSPACE_DIR=raw, VLE_LOG_DIR=raw)
            subprocess.run([sys.executable, str(evaluator)], check=True, env=env)
            result = float((temp / "reward.txt").read_text().strip())
            report = load(temp / "report.json")
            assert result == trial["reward"]
            assert report == {"reward": trial["reward"], **trial["detail"]}
            print(kind, report)


if __name__ == "__main__":
    run()
