"""Check author evidence with the shipped verifier. Add --scan to repeat full search."""

import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

here = Path(__file__).resolve().parent
task = here.parent
tests = task / "tests"


def check(condition, description):
    if not condition:
        raise RuntimeError(description)


def read(rel):
    return json.loads((here / rel).read_text(encoding="utf-8"))


def run(rel):
    return json.loads(subprocess.check_output([sys.executable, str(here / rel)]))


def score(obj, expected):
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        pred = d / "answer.json"
        report = d / "report.json"
        reward = d / "reward.txt"
        pred.write_text(json.dumps(obj), encoding="utf-8")
        subprocess.run(
            [
                sys.executable,
                str(tests / "evaluate.py"),
                "--gt",
                str(tests / "gt.json"),
                "--pred",
                str(pred),
                "--report",
                str(report),
                "--reward",
                str(reward),
            ],
            check=True,
        )
        check(reward.read_text().strip() == str(expected), "wrong reward")
        check(json.loads(report.read_text())["reward"] == expected, "wrong report")


for filename, digest in read("manifest.json").items():
    check(
        hashlib.sha256((task / filename).read_bytes()).hexdigest() == digest, filename
    )
gt = read("../tests/gt.json")
measured = run("apex_audit.py")
check(measured["seconds"] == gt["last_apex_seconds"], "apex")
check(
    set(measured["threshold_sweep"].values()) == {measured["measured_frame"]},
    "apex stability",
)
results = read("baseline.json")
for trial in [*results["visual_trials"], results["text_only"]]:
    score(trial["prediction"], trial["reward"])
fresh = "--scan" in sys.argv
search = run("replay_evidence.py") if fresh else read("search_result.json")
check(len(search["search"]) == 12, "grid size")
check(all(len(row["matches"]) == 1 for row in search["search"]), "candidate count")
check(search["prediction"] is not None, "no consensus")
score(search["prediction"], 1)
print("PASS", "full rescan" if fresh else "saved scan", search["prediction"])
