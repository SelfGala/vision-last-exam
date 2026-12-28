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


def ellipse(r):
    return cv.getStructuringElement(cv.MORPH_ELLIPSE,(2*r+1,2*r+1))


def expand(x,r):
    return cv.dilate(x.astype("u1"),ellipse(r)) > 0


def large(x,n):
    _, labels, stats, _ = cv.connectedComponentsWithStats(x.astype("u1"))
    return (labels>0) & (stats[:,4][labels]>=n)


def segments(path):
    x = cv.GaussianBlur(cv.imread(str(path),cv.IMREAD_UNCHANGED),(5,5),.94)
    medium = (x>.019) & (x<.051)
    shell = large(x>.051,95)
    seed = cv.erode((medium & ~expand(shell,1)).astype("u1"),ellipse(6))>0
    candidate = large(expand(large(seed,86),7) & medium & ~expand(shell,2),190)
    hull = np.zeros_like(x,"u1")
    cv.fillConvexPoly(hull,cv.convexHull(cv.findNonZero((x>.03).astype("u1"))),1)
    depth = cv.distanceTransform(hull,cv.DIST_L2,3)
    _, labels, stats, _ = cv.connectedComponentsWithStats(candidate.astype("u1"))
    center_dist = np.bincount(labels.ravel(),weights=depth.ravel())/stats[:,4]
    core = (labels>0) & (center_dist[labels]>=35)
    return large((x>.0135) & ~expand(core,3),75) | shell, core


def center(x):
    r, c = np.nonzero(x.any(0))
    return np.array([(c.min()+c.max())//2,(r.min()+r.max())//2])


def split(kernel):
    x0, y0 = center(kernel)
    y, x = np.nonzero(kernel.any(0))
    weights = kernel.sum(0)[y,x]
    trials = []
    # Minimize the mass in the cut, with small balance and offset penalties.
    for angle in range(0,180,2):
        a = np.radians(angle)
        d = (x-x0)*np.cos(a)+(y-y0)*np.sin(a)
        hist = np.bincount(np.clip(np.rint(d)+250,0,500).astype(int),weights=weights,minlength=501)
        acc = np.r_[0,hist.cumsum()]
        b = np.arange(235,266)
        f = (acc[b+6]-acc[b-5])/weights.sum()
        score = f + .34*(acc[b]/weights.sum()-.5)**2 + .002*((b-250)/15)**2
        idx = score.argmin()
        trials.append((score[idx],angle,b[idx]-250))
    _, angle, offset = min(trials)
    a = np.radians(angle)
    row, col = np.indices((501,501))
    cut = (col-x0)*np.cos(a)+(row-y0)*np.sin(a)-offset
    return cut, angle, offset


def matrix(angle):
    c, s = np.cos(np.radians(angle)), np.sin(np.radians(angle))
    return np.array([[c,-s],[s,c]])


def compare(volume, rot, origin, label, family, threshold):
    panels = cv.GaussianBlur(volume.astype("f").transpose(1,2,0),(11,11),1.25)
    transform = np.column_stack([rot*.5,125-origin*.5])
    view = cv.warpAffine(panels,transform,(251,251),flags=cv.INTER_LINEAR)
    img = np.hstack(list(view.transpose(2,0,1)))
    expected = cv.imread(str(assets/family/(label+".png")),0)
    assert np.array_equal(np.rint(img*255)>=threshold, expected>0), label


def check():
    truth = {}
    for info in src["files"]:
        n = info["specimen"]
        folder = raw/f"Walnut{n}"/"Reconstructions"
        if not folder.is_dir():
            folder = raw/f"W{n}"/f"Walnut{n}"/"Reconstructions"
        for fn,digest in info["inputs"].items():
            assert sha(folder/fn)==digest
        def planes(pos):
            return np.stack([segments(folder/f"fdk_pos{pos}_{z:06d}.tiff")[int(pos==3)]
                             for z in (200,250,300)])
        shell, kernel = planes(1), planes(3)
        spin = src["plan"]["clockwise"][n-1]
        orig = center(shell)
        compare(shell,matrix(spin),matrix(spin)@orig,info["shell"],"shells",80)
        side, angle, offset = split(kernel)
        rot = matrix(-angle)
        x0 = (rot @ (center(kernel)-orig))[0]+offset
        for sign, label in zip((1,-1), info["pieces"]):
            part = kernel & (side*sign>4)
            z, y, x = np.nonzero(part)
            y0 = (rot @ (np.array([x.mean(),y.mean()])-orig))[1]
            compare(part,sign*rot,sign*(rot@orig+[x0,y0]),label,"pieces",128)
            truth[label] = [info["shell"],round((angle+spin+(180 if sign<0 else 0))%360,6)]
    assert truth == recorded
    print("252 source sections, 126 masks, 84 parent IDs and orientations agree.")


if __name__ == "__main__":
    check()
