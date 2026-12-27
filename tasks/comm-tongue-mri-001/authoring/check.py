"""Reproduce the assignment and sensitivity checks from the public input files."""

import hashlib
import json
from pathlib import Path
import sys

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "solution"))
from solver import affinity, search, signals

media = root / "environment/assets"
for name, sha in json.loads((root / "authoring/inputs.json").read_text()).items():
    path = root / name if name == "instruction.md" else media / name
    assert hashlib.sha256(path.read_bytes()).hexdigest() == sha

clips = signals(media)
variants = [
    {}, dict(wh=0.2, nw=24), dict(wh=0.95, nw=36),
    dict(white=0.6, sd=0.5), dict(k=0.09, sd=1.0), dict(lag=0)
]
for setting in variants:
    weights = affinity(clips, **setting)
    scores, orders = search(weights)
    result = {f"V{i:02}": f"S{j + 1:02}" for i, j in enumerate(orders[0], 1)}
    # The comparison with the answer takes place after the unrestricted search.
    assert result == json.loads((root / "tests/gt.json").read_text())
    other = json.loads((root / "authoring/blind.json").read_text())
    cols = [int(other[f"V{k:02}"][1:]) - 1 for k in range(1, 10)]
    alt = sum(weights[i, j, cols[i], cols[j]] for i in range(9) for j in range(i))
    print(setting, "winner", scores[0], "runner-up", scores[1], "blind", alt)
    assert scores[0] > scores[1] >= alt
