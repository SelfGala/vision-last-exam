"""Check the reference, the calibration pools, the input PNGs and all labels."""
import hashlib
import itertools
import json
from pathlib import Path
import sys

import cv2
import numpy as np
from scipy.spatial.distance import cdist

HERE = Path(__file__).resolve().parent
TASK = HERE.parent
SOURCE = json.loads((HERE/"source.json").read_text(encoding="utf-8"))


def reading(image, x, y):
    patch = image[y-5:y+6, x-5:x+6]
    assert patch.shape == (11, 11)
    return float(patch.mean())


def check(root):
    truth = {}
    seen_scenes = set()
    shifts = list(itertools.product((-3, 0, 3), repeat=2))
    for tag, scene in SOURCE["panels"].items():
        directory = TASK / "environment" / "assets" / ("pane_" + tag)
        n = scene["scene"]
        seen_scenes.add(n)
        for name, digest in scene["source_sha256"].items():
            with (root / name).open("rb") as handle:
                assert hashlib.file_digest(handle, "sha256").hexdigest() == digest
        originals = sorted(p for p in (root/"input"/f"{n:02d}").glob("*.png")
                           if not p.name.endswith("rgb.png"))
        assert len(originals) == 8
        images = []
        for index, file in enumerate(originals):
            image = cv2.imread(str(file), 0)[:432]
            name = ("I_" if index < 4 else "II_") + file.name[5:]
            assert image.shape == (432, 1224)
            assert np.array_equal(image, cv2.imread(str(directory/name), 0))
            images.append(image)
        ref = cv2.imread(str(root/"gt"/f"{n:02d}"/"0000_rgb.png"), 0)[:432]
        meter = json.loads((directory/"meter.json").read_text(encoding="utf-8"))
        spots = meter["spots"]
        assert spots.keys() == scene["measurements"].keys()
        calibration = []
        for pool in meter["pools"]:
            assert len(pool["centers"]) == 6
            calibration.extend(pool["centers"])
            avg = sum(reading(ref, *p) for p in pool["centers"]) / 6
            assert round(avg, 2) == pool["mean"]
        tested = np.array(list(spots.values())).reshape(-1, 2)
        assert len(calibration) == len(set(map(tuple, calibration))) == 918
        assert len(tested) == len(set(map(tuple, tested)))
        assert cdist(calibration, tested, "chebyshev").min() > 10
        for key, (a, b) in spots.items():
            assert key not in truth
            case = scene["measurements"][key]
            pair = [reading(ref, *p) for p in (a, b)]
            assert [round(t, 7) for t in pair] == case["reference"]
            delta = pair[0] - pair[1]
            assert abs(delta) < 6 or abs(delta) > 36
            truth[key] = "T" if abs(delta) < 6 else "A" if delta > 0 else "B"
            observed = np.array([reading(im, *a) - reading(im, *b) for im in images])
            d = observed.reshape(2, 4).mean(1)
            if case["group"] == "strong":
                assert d[0] * d[1] > 0 and min(abs(d)) > 24 and max(abs(d)) < 85
            elif case["group"] == "weak":
                assert max(abs(d)) < 13
            else:
                assert case["group"] == "retained" and 24 < abs(d[0]) < 66

            def moves(x, y):
                return [reading(ref, x+i, y+j) for i, j in shifts]

            for u, v in itertools.product(moves(*a), moves(*b)):
                if truth[key] == "T":
                    assert abs(u-v) < 6
                else:
                    assert (u-v if truth[key] == "A" else v-u) > 36
    assert seen_scenes == set(range(8))
    assert truth == json.loads((TASK/"tests/gt.json").read_text(encoding="utf-8"))
    print("Verified 64 input images, 1,224 pools and 310 labels under 81 offset pairs each.")


if __name__ == "__main__":
    check(Path(sys.argv[1]))
