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


import zipfile


def check():
    path = raw/src["file"]
    assert sha(path) == src["archive_sha256"]
    labels = [p+str(k) for p in ("left","right","prone","supine") for k in range(1,8)]
    skips, truth = [], {}
    with zipfile.ZipFile(path) as archive:
        for sid,row in src["sessions"].items():
            person = row["person"]
            upper = cv.imread(str(assets/("U"+sid+".png")),cv.IMREAD_UNCHANGED)
            lower = cv.imread(str(assets/("D"+sid+".png")),cv.IMREAD_UNCHANGED)
            upper = upper.reshape(7,64,4,3,27).transpose(0,2,3,1,4).reshape(28,3,64,27)
            lower = lower.reshape(7,12,4,3,6).transpose(0,2,3,1,4).reshape(28,3,12,6)
            stamps = []
            for pose in labels:
                a = row["top"].index(pose)
                b = row["bottom"].index(pose)
                truth[f"U{sid}_{a+1:02d}"] = f"D{sid}_{b+1:02d}"
                for part in range(3):
                    tag = f"{pose}_{part}"
                    def data(sensor):
                        key = f"PoPu_data/{sensor}_data/{person}/{tag}.json"
                        rows = list(json.loads(archive.read(key))["snapshots"].values())
                        return [u["id"] for u in rows],[u[sensor+"_readings"] for u in rows]
                    ids, x = data("tactilus")
                    other, y = data("sensomatt")
                    assert ids == other and len(ids) == len(set(ids)) == 10
                    stamps.append(ids)
                    valid = []
                    for n,(p,q) in enumerate(zip(x,y)):
                        if (len(p),len(q)) == (1728,72):
                            valid.append(n)
                        else:
                            skips.append([person,tag,n,len(p),len(q)])
                    top = np.mean([x[j] for j in valid],0).reshape(64,27)
                    bottom = np.mean([y[j] for j in valid],0).reshape(12,6)[::-1]
                    codes = np.rint((np.round(bottom,1)-475)*10)
                    codes[1:-1,1:-1] = 0
                    assert np.array_equal(np.rint(np.round(top,1)*500),upper[a,part])
                    assert np.array_equal(codes,lower[b,part])
            assert hashlib.sha256(json.dumps(stamps).encode()).hexdigest() == row["paired_id_sha256"]
    assert sorted(skips)==sorted(src["excluded_snapshots"])
    assert truth == recorded
    print("50,400 paired IDs, 50,396 valid snapshots and 1,680 movement labels agree.")


if __name__ == "__main__":
    check()
