"""Reproduce all image-based comparisons. Predictions are fixed before scoring."""
import argparse
import json
from pathlib import Path
import numpy as np

import witness
from cvcompare import controls

HERE = Path(__file__).resolve().parent


def compare(guess, truth):
    assert set(guess) == set(truth)
    def degrees(vec, ref):
        c = np.dot(vec, ref) / (np.linalg.norm(vec) * np.linalg.norm(ref))
        return float(np.degrees(np.arccos(np.clip(c, -1., 1.))))
    errors = {k: degrees(guess[k], t) for k,t in truth.items()}
    values = np.array(list(errors.values()))
    rms = float(np.sqrt(np.mean(values**2)))
    return dict(correct=int((values<=5.).sum()), total=len(values),
                by_take={t: sum(x<=5. for k,x in errors.items() if k.startswith(t)) for t in "ABC"},
                max_deg=round(float(values.max()), 5), rms_deg=round(rms, 5),
                worst=max(errors, key=errors.get), reward=int(values.max() <= 5 and rms <= 4.),
                missed=[k for k,v in errors.items() if v>5.])


def diagnostic():
    frames, K, D, chart = witness.reconstruct()
    guesses, missing = controls(frames, K, D)
    for mode in ("direct", "graph", "joint"):
        guesses[mode] = witness.answers(frames, mode)
    entry = frames["C"]
    peak = {k: [round(float(v), 5) for v in val] for k,val in zip(entry["keys"], entry["chart"])}
    # A uniform change of the longitude and latitude grid on all three takes.
    for step in (.625, .9):
        guesses[f"joint-{step}"] = witness.recover(step=step)
    guesses["spectral-only-0.9"] = witness.recover(step=.9, spectral_only=True)
    truth = json.loads((HERE.parent / "tests/gt.json").read_text())
    summary = {name: compare(pred, truth) for name,pred in guesses.items()}
    cases = {}
    for key, value in truth.items():
        def err(v):
            return round(float(np.degrees(np.arccos(np.clip(np.dot(v, value) /
                         (np.linalg.norm(v) * np.linalg.norm(value)), -1, 1)))), 5)
        cases[key] = {mode: err(guesses[mode][key]) for mode in ("direct", "graph", "joint")}
    return dict(scores=summary, sift_unconnected=missing, dim_peaks=peak, errors_deg=cases)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    data = diagnostic()
    args.output.write_text(json.dumps(data, indent=2)+"\n", encoding="utf-8")
    for key, stats in data["scores"].items():
        print(key, stats["correct"], stats["by_take"], "max", stats["max_deg"], "RMS", stats["rms_deg"])
