"""Check submitted inputs, verifier behavior and blind predictions locally."""
import copy
import hashlib
import json
from pathlib import Path
import runpy
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
ASSETS = ROOT / "environment" / "assets"
grade = runpy.run_path(str(ROOT / "tests" / "evaluate.py"))["grade"]
predict = runpy.run_path(str(HERE / "metadata.py"))["predict"]


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check():
    manifest = load(HERE / "manifest.json")
    runs = load(HERE / "runs.json")
    actual = {"workspace/" + f.relative_to(ASSETS).as_posix(): digest(f)
              for f in ASSETS.rglob("*") if f.is_file()}
    actual["instruction.md"] = digest(ROOT / "instruction.md")
    assert actual == manifest
    assert runs["visual"]["manifest_sha256"] == digest(HERE / "manifest.json")
    assert runs["text"]["instruction_sha256"] == actual["instruction.md"]
    gold = load(ROOT / "tests" / "gt.json")
    a = sorted(gold)[0]
    base = json.dumps(gold)
    cases = [(s, 0) for s in ("", "[]", "null", "false", "0", "[", "{}", "{",
                              "not json", "1e999", "  ", base+"text")]
    cases += [(base, 1), (json.dumps(dict(reversed(list(gold.items())))), 1)]
    for label in [a, " "+a, a+" ", "", "unexpected"]:
        cases.append(("{"+json.dumps(label)+":"+json.dumps(gold[a])+","+base[1:], 0))
    deleted = copy.deepcopy(gold)
    del deleted[a]
    cases.append((json.dumps(deleted), 0))
    for token in ["true", "null", "NaN", "Infinity", "-Infinity", "{}", "[]", '"wrong"']:
        cases.append(("{"+json.dumps(a)+":"+token+","+json.dumps(deleted)[1:], 0))
    for k, bad in ((0, "T0"), (1, False), (1, gold[a][1]+1), (1, str(gold[a][1])),
                   (2, "A-ABC"), (2, gold[a][2][::-1])):
        obj = copy.deepcopy(gold)
        obj[a][k] = bad
        cases.append((json.dumps(obj), 0))
    swapped = copy.deepcopy(gold)
    b = sorted(gold)[1]
    swapped[a], swapped[b] = swapped[b], swapped[a]
    cases.append((json.dumps(swapped), 0))
    with TemporaryDirectory() as folder:
        dest = Path(folder) / "answer.json"
        for i, (payload, expected) in enumerate(cases):
            dest.write_text(payload, encoding="utf-8")
            try:
                got = grade(dest)[0]
            except (ValueError, TypeError, KeyError, ArithmeticError, RecursionError):
                got = 0
            assert got == expected, (i, expected, got)
        dest.write_text(json.dumps(predict(ASSETS)), encoding="utf-8")
        assert grade(dest) == (0, runs["metadata"]["detail"])
        print("metadata", grade(dest))
        earlier = load(HERE / "intermediate.json")
        for label in ("coarse", "pairwise"):
            dest.write_text(json.dumps(earlier[label]), encoding="utf-8")
            result = grade(dest)[1]
            assert result["correct"] == runs["visual"]["intermediate_hits"][label]
            print(label, "intermediate", result)
    for key in ("visual", "text"):
        file = HERE / (key + ".json")
        assert digest(file) == runs[key]["answer_sha256"]
        assert grade(file) == (runs[key]["reward"], runs[key]["detail"])
        print(key, grade(file))
    print(len(cases), "verifier checks and", len(manifest)-1, "workspace inputs verified.")


if __name__ == "__main__":
    check()
