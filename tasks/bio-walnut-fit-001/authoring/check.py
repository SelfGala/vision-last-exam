"""Run with python authoring/check.py. No source data or network required."""
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from decimal import Decimal
import copy
import runpy

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
ASSETS = ROOT / "environment" / "assets"
bench = runpy.run_path(str(ROOT/"tests"/"evaluate.py"))


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def fingerprints():
    def sha(path):
        return hashlib.sha256(path.read_bytes()).hexdigest()
    expected = load(HERE / "manifest.json")
    actual = {x.relative_to(ASSETS).as_posix():sha(x) for x in ASSETS.rglob("*") if x.is_file()}
    actual["instruction.md"] = sha(ROOT / "instruction.md")
    assert actual == expected
    assert sha(HERE/"manifest.json") == load(HERE/"runs.json")["visual"]["manifest_sha256"]
    return len(actual)-1


def check():
    gold = load(ROOT / "tests" / "gt.json")
    a = sorted(gold)[0]
    clone = lambda: copy.deepcopy(gold)
    base = json.dumps(gold, ensure_ascii=False)
    cases = [("",0), ("[]",0), ("null",0), ("false",0), ("0",0), ("[",0),
             ("{}",0), ("{",0), ("not json",0), ("1.0e999",0), (" "*44,0),
             (base,1), (base+"text",0), (json.dumps(dict(reversed(list(gold.items())))),1)]
    for label in [a, " "+a, a+" ", "", "unexpected"]:
        cases.append(("{"+json.dumps(label)+":"+json.dumps(gold[a])+","+base[1:],0))
    deleted = clone()
    del deleted[a]
    cases.append((json.dumps(deleted),0))
    for payload in ["true","null","NaN","Infinity","-Infinity","{}","[]",'"bad"']:
        bad = "{"+json.dumps(a)+":"+payload+","+json.dumps(deleted)[1:]
        cases.append((bad,0))

    for delta, ok in [(10,1),(10.000001,0),(-10,1),(-10.000001,0)]:
        q = {k:[v[0],v[1],round((v[2]+delta)%360,6)] for k,v in gold.items()}
        cases.append((json.dumps(q),ok))
    shell, flip, yaw = gold[a]
    for value in (["S00", flip, yaw], [shell, 1-flip, yaw], [shell, 2, yaw],
                  [shell, bool(flip), yaw], [shell, flip, True], [shell, flip, 360],
                  [shell, flip, -.01], [shell, str(flip), yaw], [shell, yaw], gold[a]+[1]):
        q = clone()
        q[a] = value
        cases.append((json.dumps(q),0))
    with TemporaryDirectory() as folder:
        dest = Path(folder) / "answer.json"
        for i, (content, expected) in enumerate(cases):
            dest.write_text(content, encoding="utf-8")
            try:
                got = bench["grade"](dest)[0]
            except (ValueError, TypeError, KeyError, ArithmeticError, RecursionError):
                got = 0
            assert got == expected, (i, expected, got)
    print(json.dumps({"input_files":fingerprints(), "verifier_checks":len(cases)}))


def check_visual(row, current, path):
    assert row["manifest_sha256"] == hashlib.sha256((HERE / "manifest.json").read_bytes()).hexdigest()
    assert row["verifier_sha256"] == hashlib.sha256((ROOT / "tests" / "evaluate.py").read_bytes()).hexdigest()
    record, = [item for item in current if item["answer_file"] == path.name]
    assert record["manifest"] == row["manifest_sha256"]
    for field in ("effort", "answer_sha256", "reward", "detail"):
        assert record[field] == row[field]

    gold = bench["load"](ROOT / "tests" / "gt.json")
    pred = bench["load"](path)
    errors = {}
    for piece, (shell, face, angle) in gold.items():
        if pred[piece][:2] == [shell, face]:
            delta = abs(pred[piece][2] - angle)
            errors[piece] = min(delta, 360 - delta)
    rms = (sum(x*x for x in errors.values()) / len(errors)).sqrt()
    assert abs(float(rms) - row["rms_deg_on_matched"]) <= 0.0000005
    assert sorted(k for k, v in errors.items() if v == max(errors.values())) == row["worst_piece_ids"]
    failed = {gold[k][0] for k in gold if k not in errors or errors[k] > 10}
    assert len({g[0] for g in gold.values()} - failed) == row["fully_correct_shells"]


def check_trials():
    runs = load(HERE / "runs.json")
    controls = runpy.run_path(str(HERE / "nonvisual.py"))
    controls["verify_headers"](ASSETS)
    assert controls["prompt_only"]() == load(HERE / "text.json")
    assert controls["byte_size"](ASSETS) == load(HERE / "metadata.json")
    results = {}
    current = [row for row in load(HERE / "iterations.json") if row["submitted_inputs"]]
    assert len(current) == 2
    for key in ("visual", "high", "text", "metadata"):
        row = runs[key]
        path = HERE / row["answer_file"]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == row["answer_sha256"]
        reward, detail = bench["grade"](path)
        assert reward == row["reward"] and detail == row["detail"]
        results[key] = {"reward": reward, **detail}
        if key in ("visual", "high"):
            check_visual(row, current, path)
    assert runs["visual"]["harness_prompt_sha256"] == runs["high"]["harness_prompt_sha256"]
    assert results["text"]["reward"] == results["metadata"]["reward"] == 0

    # Keep the submitted version 2 and its two predictions independently replayable.
    old = HERE / "history"
    legacy = runpy.run_path(str(old / "evaluate.py"))
    for key, record in runs["previous"].items():
        path = old / record["answer_file"]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == record["answer_sha256"]
        reward, detail = legacy["grade"](path)
        assert reward == record["reward"] and detail == record["detail"]
        results["previous_" + key] = {"reward": reward, **detail}
    column = old / "column"
    pilot = load(column / "run.json")
    answer = column / pilot["answer_file"]
    assert hashlib.sha256(answer.read_bytes()).hexdigest() == pilot["answer_sha256"]
    assert hashlib.sha256((column / "manifest.json").read_bytes()).hexdigest() == pilot["manifest_sha256"]
    earlier = load(column / "manifest.json")
    current = load(HERE / "manifest.json")
    assert set(current) == set(earlier)
    assert sorted(k for k in current if current[k] != earlier[k]) == ["instruction.md", "profiles.png"]
    for k in ("instruction.md", "profiles.png"):
        assert hashlib.sha256((column / k).read_bytes()).hexdigest() == earlier[k]
    reward, detail = bench["grade"](answer)
    assert reward == pilot["reward"] and detail == pilot["detail"]
    results["column_profile"] = {"reward": reward, **detail}
    locked = load(HERE / "frozen.json")
    names = {"prompt": ROOT/"instruction.md", "manifest": HERE/"manifest.json",
             "verifier": ROOT/"tests"/"evaluate.py", "truth": ROOT/"tests"/"gt.json",
             "source": HERE/"source.json", "evidence": HERE/locked["evidence_file"]}
    assert all(hashlib.sha256(path.read_bytes()).hexdigest() == locked[k] for k,path in names.items())
    reward, detail = bench["grade"](names["evidence"])
    assert reward == 1 and detail == locked["detail"]
    results["reconstruction"] = {"reward": reward, **detail}
    return results


if __name__ == "__main__":
    check()
    print(json.dumps(check_trials(), indent=2))
