"""Compare the same partial views under explicit geometric assumptions."""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "solution"))
import compute as model


def measure(pred, gold):
    delta = {k: float(np.linalg.norm(np.array(v)-gold[k])) for k, v in pred.items()}
    errors = np.array(list(delta.values()))
    return dict(max_mm=round(float(errors.max()), 5), rms_mm=round(float(np.mean(errors**2)**.5), 5),
                within_5mm=int((errors <= 5).sum()), worst=max(delta, key=delta.get))


def compare():
    v = model.read_views(ROOT / "environment" / "assets")
    ref, Ps, edges, limits, ticks = v
    offsets = model.registration(ref, Ps, edges)
    shift = model.tick_pitch(ref, Ps, offsets, ticks)
    rest = model.rest_grid(ref)
    ans = {"rigid_plane": [], "one_stage": []}
    for i in range(1, 21):
        init = model.init(edges[:, i], rest, ref, Ps, offsets)
        ans["rigid_plane"].append(init)
        ans["one_stage"].append(model.geometry(edges[:, i], Ps, rest, offsets, init, limits,
                                               [t[i] for t in ticks], shift))
    ans["no_ticks"] = model.fit(v, wt=0)
    ans["joint"] = model.fit(v)
    ans["alternative_weight"] = model.fit(v, b=.27, wt=.30)
    gold = json.loads((ROOT / "tests" / "gt.json").read_text())
    summary = {name: measure(model.points(x), gold) for name, x in ans.items()}
    positions = model.points(ans["joint"])
    # Evaluate projections separately inside and outside the binocular overlap.
    multiview = {}
    examples = {}
    for name, point in gold.items():
        pixels = [model.rays(np.array([point]), P)[0][0] for P in Ps]
        count = sum(-.5 <= x < w-.5 and -.5 <= y < 374.5 for (x, y), w in zip(pixels, [270, 280]))
        multiview.setdefault(str(int(count)), {})[name] = positions[name]
    for name in [summary["one_stage"]["worst"], summary["joint"]["worst"]]:
        examples[name] = {method: round(float(np.linalg.norm(
            np.array(model.points(x)[name]) - gold[name])), 5) for method, x in ans.items()}
    return {"fits": summary, "by_views": {k: measure(d, gold) for k, d in multiview.items()},
            "offsets_px": np.round(offsets, 4).tolist(), "examples_mm": examples}


if __name__ == "__main__":
    print(json.dumps(compare(), indent=2))
