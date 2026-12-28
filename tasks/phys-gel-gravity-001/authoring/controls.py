"""Compare width and shape measurements, optionally on the prior revision too."""
import argparse
from itertools import product
import json
from pathlib import Path
import sys
import tempfile

import cv2 as cv
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "solution"))
sys.path.insert(0, str(ROOT / "tests"))
from solver import cap_score, profile, metrics, classify, bands
from evaluate import judge

LEGACY = {"wide": ["P01", "P03", "P08", "P09"],
          "reflective": ["P02", "P05"], "narrow": ["P04", "P06", "P07", "P10"]}
LEVELS = (18, 20, 22, 24, 26)


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def read_images(folder, ids):
    return {p: cv.imread(str(folder / (p + ".png")), cv.IMREAD_GRAYSCALE)
            for p in ids}


def span(x):
    return int(x[-1] - x[0]) if len(x) else 0


def widths(im, t, stacked):
    im = im.astype(int)
    rows = range(110, 121) if stacked else [116]
    return int(np.median([span(np.flatnonzero(abs(im[y] - im[10]) > t)) for y in rows]))


def edge_width(im, y=116):
    strip = np.median(im[y-1:y+2], axis=0)
    edges = np.flatnonzero(abs(np.diff(strip)) > 12)
    return span(edges[(edges > 6) & (edges < 286)])


def evaluate(scores, groups, gt, tmp):
    """Lower score predicts flight. Ties use ID order. Also report optimal tie breaks."""
    pred, ties, gains = {}, 0, 0
    for ids in groups.values():
        order = sorted(ids, key=lambda p: (scores[p], p))
        n = len(order) // 2
        for i, p in enumerate(order):
            pred[p] = "flight" if i < n else "ground"
        boundary = scores[order[n]]
        if scores[order[n-1]] == boundary:
            ties += 1
            tied = [p for p in order if scores[p] == boundary]
            k = sum(pred[p] == "flight" for p in tied)
            m = sum(gt[p] == "flight" for p in tied)
            gains += sum(pred[p] != gt[p] for p in tied) - abs(k - m)
    assert set(pred) == set(gt)
    correct = sum(pred[p] == gt[p] for p in gt)
    tmp.write_text(json.dumps(pred), encoding="utf-8")
    reward, _ = judge(gt, tmp)
    assert reward == int(correct == len(gt))
    return dict(correct=correct, total=len(gt), reward=reward, ties=ties, best=correct+gains)


def review(root, groups, pairs, tmp):
    gt = load(root / "tests/gt.json")
    imgs = read_images(root / "environment/assets", gt)
    out = {}
    for stacked, t in [(False, 30)] + [(True, t) for t in range(20, 41, 5)]:
        key = ("median" if stacked else "row116") + "_" + str(t)
        values = {p: widths(im, t, stacked) for p, im in imgs.items()}
        out[key] = evaluate(values, groups, gt, tmp)
        if pairs:
            out[key]["with_known_pairs"] = evaluate(values, pairs, gt, tmp)["correct"]
            out[key]["P23_P06"] = [values[p] for p in ("P23", "P06")]
    return out


def straight_edge(im, bottom, threshold, fraction):
    y, x = np.indices(im.shape)
    grad = abs(np.diff(im.astype(int), axis=1))
    distance = abs(x[:, 1:] - im.shape[1] // 2)
    edge = (grad > threshold) & (distance > 12) & (distance < 140)
    rows = np.flatnonzero((np.arange(len(im)) > 15) & (edge.sum(1) >= 2))
    if not len(rows) or rows[0] >= bottom:
        return 0.
    h = bottom - int(rows[0])
    width = span(np.flatnonzero(edge[round(bottom - fraction*h)]))
    return -h / width if width else 0.


def ruler_tests(images, bottom, sets, gt, tmp):
    values = []
    for fraction, level, shift in product((.25, 1/3, .4, .5, .6, .7),
                                          range(8, 25, 2), (-2, 0, 2, 4)):
        score = {p: straight_edge(img, bottom[p]+shift, level, fraction)
                 for p, img in images.items()}
        values.append(evaluate(score, sets, gt, tmp))
    return dict(settings=len(values), perfect=sum(v["reward"] for v in values),
                best=max(v["correct"] for v in values),
                best_with_ideal_ties=max(v["best"] for v in values))


def controls(images, bottom, sets, gt, tmp):
    profiles = {}
    for p, img in images.items():
        raw = [profile(img, bottom[p], t, 0.9) for t in LEVELS]
        profiles[p] = [(h, c) for h, c in raw if h > 0]

    def rank(fn):
        values = {p: np.median([fn(h, c) for h, c in rows]) for p, rows in profiles.items()}
        return evaluate(values, sets, gt, tmp)

    chords = [rank(lambda h, c: -h/max(1, np.count_nonzero(c > cut*h)))["correct"]
              for cut in np.linspace(0.05, 0.85, 17)]
    return dict(shoulder=rank(lambda h, c: -h),
                span=rank(lambda h, c: np.count_nonzero(c)),
                height_over_span=rank(lambda h, c: -h/np.count_nonzero(c)),
                chords=chords, cap_without_size_bands=rank(lambda h, c: -cap_score(h, c)))


def sensitivity(images, bottom, sets, gt):
    full = {v: 0 for v in (1.75, 2., 2.25, 2.5)}
    boundary, scores = {}, {}
    for sigma, shift, offset in product((0.7, 0.9, 1.1), (-2, 0, 2), (-2, 0, 2)):
        levels = [v + offset for v in LEVELS]
        record = {p: metrics(im, bottom[p], sigma=sigma, shift=shift, levels=levels)
                  for p, im in images.items()}
        for ratio in full:
            answer = {}
            for tag, ids in sets.items():
                group = {p: record[p] for p in ids}
                answer.update(classify(group, ratio))
                if (sigma, shift, offset, ratio) == (0.9, 0, 0, 2.0):
                    scores.update(group)
                    for n, names in enumerate(bands(group)):
                        flight = min((group[p][1], p) for p in names if gt[p] == "flight")
                        ground = max((group[p][1], p) for p in names if gt[p] == "ground")
                        boundary[tag+str(n+1)] = dict(ids=names, lowest_flight=flight,
                                                       highest_ground=ground, gap=flight[0]-ground[0])
            full[ratio] += int(answer == gt)
    return dict(perfect_of_27=full, boundary=boundary, length_and_score=scores)


def run(legacy, tmp):
    assets = ROOT / "environment/assets"
    groups = load(assets / "setups.json")
    sets = {k: group["images"] for k, group in groups.items()}
    bottom = {p: group["bottom"] for group in groups.values() for p in group["images"]}
    gt = load(ROOT / "tests/gt.json")
    images = read_images(assets, gt)
    pairs = {}
    for p, row in load(HERE / "source.json")["takes"].items():
        name = row["file"].replace("_0g_", "_").replace("_1g_", "_")
        pairs.setdefault(name, []).append(p)
    out = {}
    if legacy:
        out["before"] = review(legacy, LEGACY, None, tmp)
    out["after"] = review(ROOT, sets, pairs, tmp)
    edge = {p: edge_width(im) for p, im in images.items()}
    out["edges"] = evaluate(edge, sets, gt, tmp)
    out["edges"]["P23_P06"] = [edge[p] for p in ("P23", "P06")]
    out["ruler"] = ruler_tests(images, bottom, sets, gt, tmp)
    out["controls"] = controls(images, bottom, sets, gt, tmp)
    out["reference"] = sensitivity(images, bottom, sets, gt)
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--legacy", type=Path, help="Old task directory at commit 5436a85")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as folder:
        result = run(args.legacy, Path(folder) / "answer.json")
    print(json.dumps(result, indent=2))
