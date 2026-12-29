"""Replay the three predictions and verify the submitted input manifest."""
import hashlib
import json
from pathlib import Path
import sys

here = Path(__file__).resolve().parent
root = here.parent
media = root / "environment" / "assets"
sys.path.insert(0, str(root / "tests"))
from evaluate import judge


def load(file):
    return json.loads(file.read_text(encoding="utf-8"))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def by_size():
    # Use filenames and stat only. Sort ties by local ID.
    columns = [sorted(media.glob(prefix + "??.png"), key=lambda p: (p.stat().st_size, p.name))
               for prefix in ("LA", "LB", "LF", "RA", "RB", "RF")]
    return {x.stem: [p.stem for p in rest] for x, *rest in zip(*columns)}


def check():
    paths = {"instruction.md": root / "instruction.md"}
    paths.update({"workspace/"+f.name: f for f in media.iterdir()})
    assert {k: digest(p) for k, p in paths.items()} == load(here / "manifest.json")
    runs = load(here / "runs.json")
    assert runs["manifest_sha256"] == digest(here / "manifest.json")
    assert by_size() == load(here / "metadata_only.json")
    gt = load(root / "tests" / "gt.json")
    for tag in ("visual", "text_only", "metadata_only"):
        path = here / (tag+".json")
        assert digest(path) == runs[tag]["answer_sha256"]
        score, reason = judge(gt, path)
        pred = load(path)
        links = sum(a == b for k, row in gt.items() for a, b in zip(row, pred[k]))
        complete = sum(pred[k] == gt[k] for k in gt)
        assert (score, links, complete) == tuple(runs[tag][k] for k in ("reward", "links", "walkers"))
        print(f"{tag}  {links}/275 links, {complete}/55 walkers, reward {score} ({reason})")


if __name__ == "__main__":
    check()
