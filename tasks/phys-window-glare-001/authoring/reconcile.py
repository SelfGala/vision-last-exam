"""Reconcile source measurements with the task. See README for the input path."""
import hashlib
import json
import sys
from pathlib import Path

import cv2 as cv
import numpy as np

here = Path(__file__).resolve().parent
src = json.loads((here/"source.json").read_text(encoding="utf-8"))
assets = here.parent/"environment"/"assets"
recorded = json.loads((here.parent/"tests"/"gt.json").read_text(encoding="utf-8"))
raw = Path(sys.argv[1])
cv.setNumThreads(1)


def sha(path):
    with path.open("rb") as handle:
        digest = hashlib.sha256()
        for part in iter(lambda: handle.read(1048576), b""):
            digest.update(part)
        return digest.hexdigest()


def reading(image,xy):
    x,y = xy
    return float(image[y-5:y+6,x-5:x+6].mean())


def check():
    truth = {}
    for tag, pane in src["panels"].items():
        folder = assets/("pane_"+tag)
        for name, digest in pane["source_sha256"].items():
            assert sha(raw/name) == digest
        original = raw/"input"/f"{pane['scene']:02d}"
        for suffix in ("000","045","090","135"):
            image = cv.imread(str(original/(pane["lighting"]+"_"+suffix+".png")),0)
            assert np.array_equal(image[:432], cv.imread(str(folder/(suffix+".png")),0))
        ref = cv.imread(str(raw/"gt"/f"{pane['scene']:02d}"/"0000_rgb.png"),0)
        meter = json.loads((folder/"meter.json").read_text(encoding="utf-8"))
        for x,y,value in meter["reference_grid"]:
            assert abs(reading(ref,(int(x),int(y)))-value) < 0.000001
        for key,(a,b) in meter["spots"].items():
            delta = reading(ref,a)-reading(ref,b)
            assert abs(delta)<6 or abs(delta)>36
            truth[key] = "T" if abs(delta)<6 else ("A" if delta>0 else "B")
            # Independently shift each center by up to three pixels on both axes.
            def neighborhood(p):
                return [reading(ref,(p[0]+x,p[1]+y)) for x in (-3,0,3) for y in (-3,0,3)]
            for u in neighborhood(a):
                for v in neighborhood(b):
                    assert abs(u-v)<6 if truth[key]=="T" else (u-v if truth[key]=="A" else v-u)>36
    assert truth == recorded
    print("Four analyzer images per pane and 116 reference decisions verified at 81 offset pairs each.")


if __name__ == "__main__":
    check()
