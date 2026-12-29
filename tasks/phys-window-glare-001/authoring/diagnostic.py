"""Compare individual angles, pointwise calibration and pooled optical fits."""
import json
from pathlib import Path
import sys

import numpy as np
from scipy.spatial.distance import cdist

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "solution"))
import compute as c


def local(xy, x, meters, width):
    # Minimum-norm de-pooling gives each spot its group's mean. Apply the
    # original point calibration to this estimate, with the original ridge.
    n = len(meters) * 6
    u = x[:n]
    d = cdist(xy[n:], xy[:n], "sqeuclidean")
    weights = np.exp(-0.5 * d / width**2)
    k = u.shape[1]
    prod = (u[:, :, None] * u[:, None, :]).reshape(n, -1)
    gram = (weights @ prod).reshape(-1, k, k) + 1.e-4 * np.eye(k)
    rhs = weights @ (np.repeat(meters, 6)[:, None] * u)
    beta = np.linalg.solve(gram, rhs[:, :, None])[:, :, 0]
    return np.maximum(0., (x[n:] * beta).sum(1)) * 255


def metadata(meter):
    # Interpolate only the pool means and coordinates. No image reads.
    sites = np.array([z["centers"] for z in meter["pools"]]).reshape(-1, 2)
    q = np.array(list(meter["spots"].values())).reshape(-1, 2)
    y = np.repeat([z["mean"] for z in meter["pools"]], 6)
    near = np.argsort(cdist(q, sites), axis=1, kind="stable")[:, :4]
    return c.contrast(y[near].mean(1))


def controls(folder):
    meter = json.loads((folder / "meter.json").read_text(encoding="utf-8"))
    outputs = {"metadata_only": metadata(meter)}
    keys, xy, x, meters = c.observations(folder)
    q = x[len(meters)*6:] * 255
    for i, row in enumerate(q.T):
        outputs[f"angle_{i}"] = c.contrast(row)
    outputs["darker_mean"] = c.contrast(q.reshape(-1, 2, 4).mean(2).min(1))
    outputs["darkest_angle"] = c.contrast(q.min(1))
    outputs["average"] = c.contrast(q.mean(1))
    for label, features in (("I", x[:, :4]), ("II", x[:, 4:]), ("both", x)):
        for radius in (32, 48, 56, 60, 64, 72, 96, 128, 192, 384):
            v = local(xy, features, meters, radius)
            outputs[f"point_{label}_{radius}"] = c.contrast(v)
    f = c.channel_features(x)

    def fit(z, **options):
        return c.contrast(c.estimate(xy, z, meters, **options))

    outputs["first_only"] = fit(x[:, :4])
    outputs["second_only"] = fit(x[:, 4:])
    outputs["intensity_only"] = fit(x.reshape(-1, 2, 4).mean(2))
    outputs["uniform_field"] = fit(f, nx=1, ny=1)
    outputs["raw_angles_field"] = fit(x)
    outputs["compact"] = fit(f, nx=5, ny=3, ridge=1.5e-5)
    n = len(meters) * 6
    basis = c.field(xy[:n], 5, 3)
    terms = (basis[:, :, None] * f[:n, None, :]).reshape(len(meters), 6, -1)
    rank = int(np.linalg.matrix_rank(np.column_stack([np.ones(len(meters)), terms.mean(1)])))
    outputs["full"] = fit(f)
    for nx in (6, 7, 8):
        for ridge in (1.5e-5, 3.e-5, 6.e-5):
            outputs[f"field_{nx}_{ridge}"] = fit(f, nx=nx, ridge=ridge)
    return keys, outputs, rank


def main():
    panes = sorted((ROOT / "environment" / "assets").glob("pane_*"))
    data = [controls(folder) for folder in panes]
    keys = [key for k, values, rank in data for key in k]
    results = {name: np.concatenate([v[name] for _, v, rank in data]) for name in data[0][1]}
    truth = json.loads((ROOT / "tests/gt.json").read_text(encoding="utf-8"))
    target = np.array([{"T": 0, "A": 1, "B": -1}[truth[key]] for key in keys])

    def measure(values):
        margin = np.where(target == 0, 21-abs(values), target*values-21)
        worst = int(np.argmin(margin))
        def score(threshold):
            return int(np.sum(np.sign(values)*(abs(values) >= threshold) == target))
        return dict(hits=score(21), best_integer_5_to_60=max(map(score, range(5, 61))),
                    min_margin=round(float(margin[worst]), 4), worst=keys[worst])

    scores = {k: measure(v) for k, v in results.items()}
    by_pool = json.loads((ROOT / "authoring/source.json").read_text(encoding="utf-8"))
    cases = {k: v for p in by_pool["panels"].values() for k, v in p["measurements"].items()}
    breakdown = {}
    for group in ("retained", "weak", "strong"):
        mask = [i for i, key in enumerate(keys) if cases[key]["group"] == group]
        v = target[mask]
        breakdown[group] = dict(total=len(mask), tie=int(np.sum(v == 0)),
                                directed=int(np.sum(v != 0)))
    kept = [i for i, key in enumerate(keys) if cases[key]["group"] == "retained"]
    old_hits = []
    for name, values in results.items():
        if name.startswith("point_"):
            pred = np.sign(values[kept]) * (abs(values[kept]) >= 21)
            old_hits.append(int(np.sum(pred == target[kept])))
    breakdown["retained"]["best_point"] = max(old_hits)
    examples = {}
    selected = {"Q245", "Q251", "Q208", "Q242", "Q186"}
    reversed_cases = []
    for key in sorted(selected):
        i = keys.index(key)
        angles = np.array([results[f"angle_{j}"][i] for j in range(8)]).reshape(2, 4)
        examples[key] = {"reference": cases[key]["reference"], "target": truth[key],
                         "observed": angles.mean(1).round(5).tolist(),
                         "contrast": {k: round(float(results[k][i]), 4)
                                      for k in ("uniform_field", "second_only", "full")}}
    for i, key in enumerate(keys):
        if cases[key]["group"] == "strong" and target[i] != 0:
            raw = np.mean([results[f"angle_{j}"][i] for j in range(4)])
            if raw * target[i] < 0:
                reversed_cases.append(key)
    return dict(groups=breakdown, reversals=reversed_cases, examples=examples,
                compact_design_ranks=[r for _, _, r in data], scores=scores)


if __name__ == "__main__":
    print(json.dumps(main(), indent=2))
