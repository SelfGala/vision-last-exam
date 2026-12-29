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
    # Keep the exact evaluated prompt with the run. The public edit removes two height descriptions.
    trial = HERE / "trial_prompt.md"
    actual["instruction.md"] = digest(trial)
    assert actual == manifest
    revised = trial.read_text(encoding="utf-8").replace(" from above.", ".").replace(" from below,", ",")
    assert revised == (ROOT / "instruction.md").read_text(encoding="utf-8")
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
    for single, limit in ((True, 5), (False, 2)):
        for delta, expected in ((limit, 1), (limit+.000001, 0)):
            obj = copy.deepcopy(gold)
            for key in ([a] if single else gold):
                obj[key][0] = round(obj[key][0] + delta, 7)
            cases.append((json.dumps(obj), expected))
    for invalid in (False, "1", 2001, -2001):
        obj = copy.deepcopy(gold)
        obj[a][0] = invalid
        cases.append((json.dumps(obj), 0))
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
    for key in ("visual", "text"):
        file = HERE / (key + ".json")
        assert digest(file) == runs[key]["answer_sha256"]
        assert grade(file) == (runs[key]["reward"], runs[key]["detail"])
        print(key, grade(file))
    from math import dist, sqrt
    cameras = load(ASSETS / "calibration.json")["projection_matrices"]
    visual = load(HERE / "visual.json")
    groups = {1: [], 2: []}
    for name, point in gold.items():
        count = 0
        for camera, width in (("A", 270), ("B", 280)):
            u, v, w = [sum(a*b for a, b in zip(row, point+[1])) for row in cameras[camera]]
            count += int(-.5 <= u/w < width-.5 and -.5 <= v/w < 374.5)
        groups[count].append(dist(point, visual[name]))
    for n, errors in groups.items():
        print(n, "view(s):", len(errors), "max", round(max(errors), 5),
              "RMS", round(sqrt(sum(d*d for d in errors)/len(errors)), 5))
    print(len(cases), "verifier checks and", len(manifest)-1, "workspace inputs verified.")


if __name__ == "__main__":
    check()
