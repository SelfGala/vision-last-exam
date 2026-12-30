"""Verify fixed input digests and replay the visual, text and metadata predictions."""
import argparse
from decimal import Decimal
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


def check(per_view=False):
    files = {"instruction.md":root / "instruction.md"}
    files.update({"workspace/"+p.relative_to(media).as_posix():p for p in media.rglob("*") if p.is_file()})
    assert {k:hashlib.sha256(v.read_bytes()).hexdigest() for k,v in files.items()} == load(here / "manifest.json")
    assert metadata_only(media) == load(here / "metadata_only.json")
    runs = load(here / "runs.json")
    assert runs["manifest_sha256"] == hashlib.sha256((here / "manifest.json").read_bytes()).hexdigest()
    assert runs["isolated"]["manifest_sha256"] == runs["manifest_sha256"]
    gt = load(root / "tests" / "gt.json")
    pilot = runs["history"][-1]
    assert pilot["manifest_sha256"] != runs["manifest_sha256"]
    assert hashlib.sha256((here / "pilot.json").read_bytes()).hexdigest() == pilot["answer_sha256"]
    assert load(here / "pilot.json") == gt
    with tempfile.TemporaryDirectory() as tmp:
        directory = Path(tmp)
        for name in ["visual", "text_only", "metadata_only", "isolated"]:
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
            errors = {}
            for key in sorted(gt):
                delta = abs(Decimal(str(pred[key])) - Decimal(str(gt[key])))
                errors[key] = min(delta, 360 - delta)
            hits = sum(e <= Decimal("0.91") for e in errors.values())
            assert hits == runs[name]["correct"]
            if name == "isolated":
                run = runs[name]
                report = load(directory / "report.json")
                assert hits == report["correct"] and report["total"] == run["total"]
                assert report["max"] == run["max_error_deg"] == float(max(errors.values()))
                assert report["rms"] == run["rms_error_deg"]
                assert sum(e == 0 for e in errors.values()) == run["exact"]
                if per_view:
                    print("view,prediction_deg,recorded_deg,circular_error_deg,within_0.91deg")
                    for key, error in errors.items():
                        hit = int(error <= Decimal("0.91"))
                        print(f"{key},{pred[key]},{gt[key]},{error},{hit}")
            if not per_view:
                print(f"{name}: {hits}/{len(gt)}, reward={reward:g}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--per-view", action="store_true", help="Print isolated-run errors as CSV")
    check(per_view=parser.parse_args().per_view)
