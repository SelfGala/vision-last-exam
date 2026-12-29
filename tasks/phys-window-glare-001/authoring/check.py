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
    assert sha(HERE/"manifest.json") == load(HERE/"runs.json")["visual"]["manifest"]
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

    # A legal-looking but wrong identity must fail even if all IDs are present.
    swap = clone()
    b = next(k for k in gold if gold[k] != gold[a])
    swap[a], swap[b] = swap[b], swap[a]
    cases.append((json.dumps(swap),0))
    swap[b] = swap[a]
    cases.append((json.dumps(swap),0))
    with TemporaryDirectory() as folder:
        dest = Path(folder) / "answer.json"
        for i, (content, expected) in enumerate(cases):
            dest.write_text(content, encoding="utf-8")
            try:
                got = bench["grade"](dest)[0]
            except (ValueError, TypeError, KeyError, ArithmeticError, RecursionError):
                got = 0
            assert got == expected, (i, expected, got)
    runs = load(HERE / "runs.json")
    for key, score in (("visual", 1), ("text", 0), ("metadata", 0)):
        path = HERE / (key + ".json")
        reward, detail = bench["grade"](path)
        record = runs[key]
        assert reward == score == record.get("reward", record.get("raw_reward"))
        expected = record.get("detail", record.get("raw_detail"))
        assert detail.keys() == expected.keys()
        for name, value in detail.items():
            if isinstance(value, float):
                assert abs(value - expected[name]) < 1.e-12
            else:
                assert value == expected[name]
        if "answer_sha256" in record:
            assert hashlib.sha256(path.read_bytes()).hexdigest() == record["answer_sha256"]
    print(json.dumps({"input_files":fingerprints(), "verifier_checks":len(cases)+3,
                      "visual":1, "prompt_only":0, "metadata_only":0}))


if __name__ == "__main__":
    check()
