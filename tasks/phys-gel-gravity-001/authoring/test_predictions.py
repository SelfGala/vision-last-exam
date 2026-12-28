"""Exercise the real CLI, including its exit status and both verifier outputs."""

import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

# No media. Generate controls from the ordering in the public instructions.
ids = [f"P{i:02d}" for i in range(1, 45)]
labels = ["flight"] * 22 + ["ground"] * 22
alternating = ["flight", "ground"] * 22
patterns = [labels[i:] + labels[:i] for i in range(len(ids))] + [alternating, alternating[::-1]]
order_only = [json.dumps(dict(zip(ids, seq))) for seq in patterns]

root = Path(__file__).resolve().parents[1]
tests = root / "tests"
gt = tests / "gt.json"
target = json.loads(gt.read_text(encoding="utf-8"))
a = next(iter(target))
b = next(k for k in target if target[k] != target[a])
entry = json.dumps(a) + ":" + json.dumps(target[a])
exact = json.dumps(target)
wrong = dict(target)
wrong[a], wrong[b] = wrong[b], wrong[a]
rejected = order_only + [
    Path(__file__).with_name("text_only.json").read_bytes(),
    None, b"\xff", b"{", b"", b"[]", b"true", b"null", b"{}",
    json.dumps(wrong), json.dumps({**target, b: target[a]}),
    json.dumps({k: v for k, v in target.items() if k != a}),
    json.dumps({**target, " " + a: target[a]}),
    exact[:-1] + "," + entry + "}",
    exact.replace(json.dumps(a), json.dumps(a.lower()), 1),
    exact.replace(json.dumps(target[a]), "NaN", 1),
    exact.replace(json.dumps(target[a]), "Infinity", 1),
    exact + " trailing text",
    "[" * 1500 + "]" * 1500,
]
rejected.extend(json.dumps({**target, a: v}) for v in (1, True, [], {}, None, " " + target[a]))
blind = (root / "authoring/blind.json").read_bytes()
with TemporaryDirectory() as tmp:
    d = Path(tmp)
    for i, (expected, body) in enumerate([(1, exact), (int(json.loads(blind) == target), blind)] + [(0, s) for s in rejected]):
        trial = d / str(i)
        trial.mkdir()
        pred, report, reward = (trial / x for x in ("answer.json", "report.json", "reward.txt"))
        if body is not None:
            pred.write_bytes(body if isinstance(body, bytes) else body.encode())
        subprocess.run([
            sys.executable, str(tests / "evaluate.py"), "--gt", str(gt),
            "--pred", str(pred), "--report", str(report), "--reward", str(reward),
        ], check=True, stdout=subprocess.DEVNULL)
        assert int(reward.read_text()) == expected, i
        assert json.loads(report.read_text())["reward"] == expected, i
print("Verified", len(rejected) + 2, "predictions")

print("All", len(order_only), "prompt-order controls scored zero.")
