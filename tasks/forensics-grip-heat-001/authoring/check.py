"""Run with python authoring/check.py. No source data or network required."""
import argparse
import math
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
    assert sha(HERE/"manifest.json") == load(HERE/"runs.json")["visual"]["manifest"]
    return len(actual)-1


def check(per_tip=False):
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

    swap = clone()
    swap["set"] = "S99"
    cases.append((json.dumps(swap),0))
    for eps, ok in [(20,1),(20.000001,0)]:
        q = clone()
        q[a][0][0] = round(q[a][0][0]+eps, 7)
        cases.append((json.dumps(q),ok))
    for eps, ok in [(12,1),(12.000001,0)]:
        q = clone()
        for k in q:
            if k != "set":
                for point in q[k]:
                    point[0] = round(point[0]+eps,7)
        cases.append((json.dumps(q),ok))
    q = clone()
    q[a][0][0] = True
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
    for key, score in (("visual",1),("text",0)):
        assert bench["grade"](HERE / (key+".json"))[0] == score
    inputs = fingerprints()
    run = load(HERE / "runs.json")["isolated"]
    assert hashlib.sha256((HERE / "manifest.json").read_bytes()).hexdigest() == run["manifest_sha256"]
    path = HERE / "isolated.json"
    assert hashlib.sha256(path.read_bytes()).hexdigest() == run["answer_sha256"]
    reward, detail = bench["grade"](path)
    pred = bench["load"](path)
    truth = bench["load"](ROOT / "tests" / "gt.json")
    assert reward == run["reward"] and pred["set"] == run["predicted_set"]
    assert (pred["set"] == truth["set"]) == run["correct_set"]
    digits = ("thumb", "index", "middle", "ring", "little")
    errors = []
    if per_tip:
        print("object,digit,euclidean_error_mm,within_20mm")
    for obj, target in truth.items():
        if obj == "set":
            continue
        for finger, point, ref in zip(digits, pred[obj], target, strict=True):
            squared = sum((x - y)**2 for x, y in zip(point, ref, strict=True))
            errors.append(squared)
            if per_tip:
                print(f"{obj},{finger},{math.sqrt(squared):.6f},{int(squared <= 20**2)}")
    assert len(errors) == run["total"] == 20
    assert sum(e <= 20**2 for e in errors) == run["within_20mm"]
    assert math.sqrt(max(errors)) == run["max_error_mm"]
    assert math.sqrt(sum(errors) / len(errors)) == run["rms_error_mm"]
    if run["correct_set"]:
        assert detail["max"] == run["max_error_mm"] and detail["rms"] == run["rms_error_mm"]
    if not per_tip:
        print(json.dumps({"input_files": inputs, "verifier_checks": len(cases) + 3,
                          "visual": 1, "prompt_only": 0, "isolated": reward}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--per-tip", action="store_true", help="Print isolated-run errors as CSV")
    check(per_tip=parser.parse_args().per_tip)
