"""Compare photometric, spatial and learned local scores with all six assignments."""
import json
from itertools import permutations
from pathlib import Path

import cv2 as cv
import numpy as np
from scipy.spatial.distance import cdist

T = Path(__file__).resolve().parents[1]
A = T / "environment/assets"
P = np.array(list(permutations(range(3))))
D = json.loads((A / "log.json").read_text())
G = json.loads((T / "tests/gt.json").read_text())


def grid(im, p, d):
    x, y = p
    s = np.linspace(-.75, .75, 29) * d
    yy, xx = np.meshgrid(s + y, s + x, indexing='ij')
    bgr = cv.remap(im, np.float32(xx), np.float32(yy), cv.INTER_LINEAR, borderMode=cv.BORDER_REFLECT)
    g = cv.cvtColor(bgr, cv.COLOR_BGR2GRAY).astype(float)
    hue = cv.cvtColor(bgr, cv.COLOR_BGR2HSV)
    rgb = bgr.astype(float)
    radial = np.hypot(xx-x, yy-y)/d
    acc = {}
    for size in (.14, .26, .38):
        inside = radial < size
        outer = (radial >= size) & (radial < size+.12)
        acc[f'light_{size}'] = g[inside].mean()
        acc[f'flat_{size}'] = -rgb[inside].std(0).mean()
        acc[f'chroma_{size}'] = hue[inside][:,1].mean()
        acc[f'contrast_{size}'] = g[inside].mean()-g[outer].mean()
        acc[f'edge_{size}'] = g[outer].std()-g[inside].std()
        acc[f'uniform_{size}'] = -np.linalg.norm(rgb[inside]-rgb[14,14],axis=1).mean()
    return acc


def run():
    examples = {}
    feat = {}
    for name, view in D['views'].items():
        image = cv.imread(str(A/(name+'.png')))
        d = view['pitch']
        demos = np.array(view['examples'])
        examples[name] = np.array([list(grid(image, q, d).values()) for q in demos])
        for key, row in D['batches'].items():
            if row['photo'] != name:
                continue
            xy = [(x,y) for x in row['x'] for y in row['y']]
            vals = [grid(image, q, d) for q in xy]
            matrices = {k:np.array([z[k] for z in vals]).reshape(3,3) for k in vals[0]}
            features = np.stack(list(matrices.values()),2).reshape(9,-1)
            matrix = np.concatenate([features, examples[name]])
            scale = np.maximum(matrix.std(0), 1.)
            gap = cdist(features/scale, examples[name]/scale)
            matrices["nearest_example"] = -gap.min(1).reshape(3,3)
            matrices["mean_example"] = -gap.mean(1).reshape(3,3)
            matrices["away_from_known"] = cdist(xy,demos).min(1).reshape(3,3)
            feat[key] = matrices
    stats = {}
    for method in next(iter(feat.values())):
        pred = {}
        for k,z in feat.items():
            scores = z[method][np.arange(3), P].sum(1)
            pred[k] = (P[scores.argmax()]+1).tolist()
        stats[method] = sum(g == pred[k] for k,g in G.items())
    return stats


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
