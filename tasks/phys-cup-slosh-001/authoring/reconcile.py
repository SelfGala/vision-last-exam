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
        return hashlib.file_digest(handle, "sha256").hexdigest()


from scipy.ndimage import median_filter


def video(path, n):
    rows = []
    reader = cv.VideoCapture(str(path))
    for _ in range(n):
        ok, im = reader.read()
        assert ok
        small = cv.resize(im, (480,270), interpolation=cv.INTER_AREA)
        x = .5*(small[:,:,0].astype("f") + small[:,:,1].astype("f"))
        rows.append(x[:,144:402])
    reader.release()
    return np.stack(rows).astype("u1")


def onset(x):
    v = np.clip((x.astype(float)-92)/36, -1., 1.)
    h = median_filter(v.cumsum(1).argmax(1)+1, size=(1,5))
    y = (np.median(h[:10],0)-h)/2.8
    slope = (np.median(y[:,-22:],axis=1)-np.median(y[:,:22],axis=1))/(2*.82)
    return int(np.flatnonzero(abs(slope) > 4)[0])


def seam(x):
    # Shortest continuous path along the visible meniscus.
    score = np.clip((x.astype("f")-102)/36,-1.,1.).cumsum(1)
    score -= score.max(1,keepdims=True)
    n, height, width = score.shape
    step = np.arange(-4,5)
    prev = np.zeros((width,n,height),"i1")
    f = score[:,:,0].copy()
    for i in range(1,width):
        padded = np.pad(f,((0,0),(4,4)),constant_values=-1e8)
        cost = np.stack([padded[:,j:j+height]-.22*d*d for j,d in enumerate(step)]).astype("f")
        prev[i] = cost.argmax(0)-4
        f = cost.max(0)+score[:,:,i]
    edge = np.zeros((n,width),int)
    edge[:,-1] = f.argmax(1)
    for i in range(width-1,0,-1):
        edge[:,i-1] = edge[:,i]+prev[i,np.arange(n),edge[:,i]]
    return edge+1


def check():
    pairs = {}
    for row in src["takes"]:
        vid = raw/"Videos"/row["capture"]
        csv = raw/"Trajectories"/row["command"]
        assert vid.stem == csv.stem == row["take"]
        assert sha(vid) == row["video_sha256"] and sha(csv) == row["track_sha256"]
        ts = np.loadtxt(csv, delimiter=",", skiprows=1)[:,[0,7,8,9]]
        provided = np.loadtxt(assets/"motion"/(row["motion"]+".csv"),delimiter=",",skiprows=1)
        assert np.allclose(ts, provided, rtol=1e-10, atol=1e-10)
        frames = video(vid,row["end_frame_inclusive"]+1)
        start = onset(frames)+36
        assert start == row["start_frame"] == len(frames)-24
        outline = seam(np.concatenate([frames[:8],frames[start:]]))
        edge = np.rint(128+outline[8:]-np.median(outline[:8],0)).clip(0,256)
        strip = cv.imread(str(assets/"cup"/(row["cup"]+".png")),0)
        tile = strip.reshape(4,256,6,258).transpose(0,2,1,3).reshape(24,256,258)
        assert np.array_equal((tile==0).sum(1),edge)
        pairs[row["cup"]] = row["motion"]
    assert pairs == recorded
    print("15 source-file joins, 15 tracks and 360 silhouette panels agree.")


if __name__ == "__main__":
    check()
