"""Run each prediction through the submission CLI and read both outputs."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

# No media. Use the middle half-pixel either way and all three time quartiles.
order_only = [json.dumps({"x": x0, "age": a0})
              for x0 in (175, 176) for a0 in (9, 18, 27)]

task = Path(__file__).resolve().parents[1]
gt = task / "tests/gt.json"
key = json.loads(gt.read_text(encoding="utf8"))
x = key["x"]
age = key["age"]
accepted = [json.dumps({"age": age + t, "x": x + col})
            for t in (-1, 0, 1) for col in (-5, 0, 5)]
rejected = order_only + [
    Path(__file__).with_name("text_only.json").read_bytes(),
    None, b"", b"{", b"\xff", b"{}", b"true", b"0", b"null", b"[]",
    b'{"age": 1, "x": 0}', b'{"x": NaN, "age": 1}', b'{"x": 0, "age": Infinity}',
    json.dumps(key) + " trailing",
    json.dumps(key)[:-1] + ',"x":' + str(x) + '}',
    json.dumps({"age": age}), json.dumps({"x": x}),
    json.dumps({**key, "extra": x}), "[" * 1500 + "]" * 1500,
    (task / "authoring/blind.json").read_bytes(),
]
for field, value in key.items():
    for invalid in (True, None, [value], {}, str(value), float(value), -1, 10000):
        rejected.append(json.dumps({**key, field: invalid}))
for shift in (-1, 1):
    rejected.extend([json.dumps({"x": x + shift * 6, "age": age}),
                     json.dumps({"x": x, "age": age + shift * 2})])
with TemporaryDirectory() as work:
    for idx, body in enumerate(accepted + rejected):
        d = Path(work) / str(idx)
        d.mkdir()
        pred, reward, report = (d / p for p in ("pred", "reward", "report"))
        if body is not None:
            pred.write_bytes(body if isinstance(body, bytes) else body.encode())
        subprocess.run([sys.executable, str(gt.with_name("evaluate.py")), "--gt", str(gt),
                        "--pred", str(pred), "--reward", str(reward), "--report", str(report)],
                       stdout=subprocess.DEVNULL, check=True)
        expected = int(idx < len(accepted))
        assert int(reward.read_text()) == expected
        assert json.loads(report.read_text())["reward"] == expected
print("Verified", len(accepted) + len(rejected), "predictions")

print("All", len(order_only), "prompt-order controls scored zero.")
