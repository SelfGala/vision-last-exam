"""Recompute the controlled comparisons on the actual 444 input images."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "solution"))
import compute as solver

ASSETS = ROOT / "environment" / "assets"


def rows(rec, order, starts, loss):
    return [(str(rec.names[starts[k]]), int(rec.frames[starts[k]]), solver.STRINGS[order[k]],
             float(loss[k])) for k in np.argsort(loss)]


def measurements(rec, table, global_table, pid):
    tracks = solver.photos(ASSETS, pid)
    scores = {}
    # Every coarse pass searches all starts, permutations and gaps.
    plain = solver.approximate(rec, table, tracks, mode="rotation")
    o, s = solver.shortlist(rec, plain, 180)
    for name in ("rotation", "forward"):
        loss = solver.exact(rec, tracks, o, s, method=name)
        scores[name] = rows(rec, o, s, loss)
    for name, bank, rolling in (("one_time", global_table, False), ("joint", table, True)):
        coarse = solver.approximate(rec, bank, tracks)
        o, s = solver.shortlist(rec, coarse, 180)
        a, b, c = solver.joint(rec, tracks, o, s, rolling=rolling)
        scores[name] = rows(rec, o, s, .5 * (a + b + .09*c))
        if rolling:
            scores["independent_translation"] = rows(rec, o, s, a)
            scores["coarse"] = rows(rec, o, s, coarse[o, np.searchsorted(rec.starts, s)])
    # A fresh tracking pass assesses sensitivity to the optical-flow window.
    scores["window_23"] = solver.match(rec, table, solver.photos(ASSETS, pid, win=23), count=175)
    return pid, scores


def metrics(pred, gold):
    return {
        "session": sum(pred[p][0] == g[0] for p, g in gold.items()),
        "session_and_start": sum(pred[p][:2] == g[:2] for p, g in gold.items()),
        "order_and_gap": sum(pred[p][2] == g[2] for p, g in gold.items()),
        "exact": sum(pred[p] == g for p, g in gold.items()),
    }


def main():
    rec = solver.Recording(ASSETS)
    table = solver.rotation_table(rec, 0, True)
    central = solver.rotation_table(rec, 0, False)
    ids = sorted(p.stem.split("_")[0] for p in (ASSETS / "burst").glob("*_A.jpg"))
    with ThreadPoolExecutor(max_workers=4) as pool:
        trials = dict(pool.map(lambda p: measurements(rec, table, central, p), ids))
    # Only after prediction do we open the labels.
    gold = json.loads((ROOT / "tests" / "gt.json").read_text())
    out = {"valid_starts": len(rec.starts), "hypotheses_per_burst": len(rec.starts)*len(solver.STRINGS)}
    for key in trials[ids[0]]:
        scores = {pid: all_scores[key] for pid, all_scores in trials.items()}
        independent = {p: list(c[0][:3]) for p, c in scores.items()}
        combined, cost = solver.allocate(scores)
        out[key] = {"local": metrics(independent, gold), "compatible": metrics(combined, gold)}
        if key == "joint":
            changed = [p for p in ids if combined[p] != independent[p]]
            out[key]["collisions_resolved"] = {p: [independent[p], combined[p]] for p in changed}
            # Every different assignment must exclude at least one selected placement.
            def alternative(p):
                c = scores.copy()
                c[p] = [x for x in c[p] if list(x[:3]) != combined[p]]
                alt, val = solver.allocate(c)
                return val-cost, {q: alt[q] for q in ids if alt[q] != combined[q]}
            margin, alternative_ids = min((alternative(p) for p in ids), key=lambda x:x[0])
            out[key]["runner_up_among_retained"] = {"cost_gap": round(margin,6), "replacements": alternative_ids}
            out[key]["examples"] = {p: [list(q[:3])+[round(q[3],5)] for q in scores[p][:3]]
                                    for p in sorted(set(changed + list(alternative_ids) + ["P068", "P079", "P104"]))}
            out[key]["by_log"] = {k: [sum(combined[p] == g for p,g in gold.items() if g[0] == k),
                                       sum(g[0] == k for g in gold.values())] for k in sorted(set(rec.names))}
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
