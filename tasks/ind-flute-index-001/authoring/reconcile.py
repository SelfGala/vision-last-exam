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


import tarfile


def check():
    assert sha(raw) == src["sha256"]
    files = json.loads((here/"indices.json").read_text(encoding="utf-8"))
    need = {v[0]:k for k,v in files.items()}
    assert len(need)==len(files)==840
    angles = {}
    with tarfile.open(raw,"r:gz") as tar:
        for item in tar:
            if item.name not in need:
                continue
            key = need[item.name]
            data = tar.extractfile(item).read()
            assert hashlib.sha256(data).hexdigest() == files[key][2]
            im = cv.imdecode(np.frombuffer(data,"u1"),0)
            assert np.array_equal(im[16:1800,640:2040],cv.imread(str(assets/key),0))
            angles[key] = float(Path(item.name).name.split("_")[0])
    assert len(angles)==840
    index = json.loads((assets/"indexes.json").read_text(encoding="utf-8"))
    truth = {}
    for cutter in index.values():
        for key,angle in cutter["calibration"].items():
            assert angle==angles[key]
        for group,names in cutter["groups"].items():
            assert all(angles[name]==round(360*files[name][1]/cutter["slots"],2) for name in names)
            first = files[names[0]][1]
            assert all(files[name][1] == (first+25*i)%cutter["slots"] for i,name in enumerate(names))
            truth[group] = angles[names[0]]
    assert truth == recorded
    print("840 released masks and 128 nominal starts agree with their original files.")


if __name__ == "__main__":
    check()
