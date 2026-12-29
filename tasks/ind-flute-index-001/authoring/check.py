"""Verify fixed input digests and replay the visual, text and metadata predictions."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from metadata import metadata_only

here = Path(__file__).resolve().parent
root = here.parent
media = root / "environment" / "assets"


def load(file):
    return json.loads(file.read_text(encoding="utf-8"))


def check():
    files = {"instruction.md":root / "instruction.md"}
    files.update({"workspace/"+p.relative_to(media).as_posix():p for p in media.rglob("*") if p.is_file()})
    assert {k:hashlib.sha256(v.read_bytes()).hexdigest() for k,v in files.items()} == load(here / "manifest.json")
    assert metadata_only(media) == load(here / "metadata_only.json")
    runs = load(here / "runs.json")
    assert runs["manifest_sha256"] == hashlib.sha256((here / "manifest.json").read_bytes()).hexdigest()
    gt = load(root / "tests" / "gt.json")
    pilot = runs["history"][-1]
    assert pilot["manifest_sha256"] != runs["manifest_sha256"]
    assert hashlib.sha256((here / "pilot.json").read_bytes()).hexdigest() == pilot["answer_sha256"]
    assert load(here / "pilot.json") == gt
    with tempfile.TemporaryDirectory() as tmp:
        directory = Path(tmp)
        for name in ["visual","text_only","metadata_only"]:
            data = (here / (name+".json")).read_bytes()
            assert hashlib.sha256(data).hexdigest() == runs[name]["answer_sha256"]
            (directory / "answer.json").write_bytes(data)
            proc = [sys.executable, str(root / "tests" / "evaluate.py")]
            if (root / "solution" / "solver.py").exists():
                proc += ["--gt", str(root / "tests" / "gt.json"), "--pred", str(directory/"answer.json"),
                         "--report", str(directory/"report.json"), "--reward", str(directory/"reward.txt")]
            subprocess.run(proc, env=dict(os.environ, VLE_WORKSPACE_DIR=tmp, VLE_LOG_DIR=tmp), check=True)
            reward = float((directory/"reward.txt").read_text(encoding="utf-8"))
            assert reward == runs[name]["reward"]
            pred = load(directory/"answer.json")
            assert set(pred)==set(gt)
            if isinstance(next(iter(gt.values())), str):
                assert sorted(pred.values()) == sorted(gt.values())
                hits = sum(pred[k]==v for k,v in gt.items())
            else:
                from decimal import Decimal
                errors = [abs(Decimal(str(pred[k]))-Decimal(str(v))) for k,v in gt.items()]
                hits = sum(min(e,360-e)<=Decimal("0.91") for e in errors)
            assert hits == runs[name]["correct"]
            print(f"{name}: {hits}/{len(gt)}, reward={reward:g}")


if __name__ == "__main__":
    check()
