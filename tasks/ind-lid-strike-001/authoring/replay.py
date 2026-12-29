"""Rebuild the filtered laser surface, mount list and labels from the original PLY."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.ndimage import median_filter


def surface(path):
    with path.open("rb") as stream:
        for _ in range(60):
            if b"end_header" in stream.readline():
                break
        else:
            raise ValueError("No PLY header")
        p = np.loadtxt(stream, usecols=(0, 1, 2), dtype=np.float32)
    p[:, 1] += 80
    p[:, 0] -= 80
    u, v, z = p.T
    mask = np.hypot(u, v) > 58
    for _ in range(3):
        a = np.column_stack([u[mask], v[mask], np.ones(mask.sum(), "f")])
        plane = np.linalg.lstsq(a, z[mask], rcond=None)[0]
        h = z - (plane[0]*u + plane[1]*v + plane[2])
        mask = (abs(h) < 0.25) & (np.hypot(u, v) > 55)
    # Tag centers measured on the 4 px/mm laser relief of the marker plate, IDs 5..8.
    centers = np.array([[554, 49], [563, 543], [65, 556], [66, 62]]) / 4
    target = np.array([[-60.5, -61.5], [60.5, -61.5], [60.5, 61.5], [-60.5, 61.5]])
    matrix = np.linalg.lstsq(np.c_[centers, np.ones(4)], target, rcond=None)[0]
    pos = np.column_stack([u + 80., 80. - v, np.ones(len(p))]) @ matrix
    ix, iy = np.floor(pos.T * 2 + 120).astype(int)
    keep = (ix >= 0) & (iy >= 0) & (ix < 240) & (iy < 240)
    cell = ix[keep] + 240*iy[keep]
    height = h[keep]
    perm = np.lexsort([height, cell])
    keys, start, count = np.unique(cell[perm], return_index=True, return_counts=True)
    grid = np.zeros(240*240, "f")
    grid[keys] = height[perm[start + count//2]]
    return grid.reshape(240, 240)


def points(grid, size=3):
    z = median_filter(grid, size=size)
    iy, ix = np.where((z > 1) & (z < 42))
    return np.column_stack([(ix-119.5)/2, (iy-119.5)/2, z[iy, ix]])


def first(cloud,azimuth,offset,lift=0.,width=8.,padding=0.):
    a=np.deg2rad(azimuth)
    c,s=np.cos(a),np.sin(a)
    x,y,z=cloud.T
    along=-s*x+c*y-offset
    inside=np.abs(along)<=width/2+padding
    x,y,z=cloud[inside].T
    d=51-c*x-s*y
    angles=np.degrees(np.arctan2(z-lift,d))
    j=angles.argmax()
    rival=angles[np.abs(d-d[j])>7]
    return float(angles[j]),float(d[j]),float(angles[j]-rival.max()) if len(rival) else 90.

def plan(grid):
    # Ignore grazing contacts using independent laser measurements alone.
    p=points(grid,3)
    q=points(grid,5)
    mounts,gt,info={}, {}, {}
    trials=[(az,off) for az in range(0,360,30) for off in (-22,-11,0,11,22)]
    import random
    random.Random(17379).shuffle(trials)
    for az,off in trials:
        m=first(p,az,off)
        others=np.array([first(cloud,az,off,padding=pad) for cloud in (p,q) for pad in (-1,0,1)])
        swing=np.abs(others[:,:2]-m[:2]).max(0)
        if swing[0]>1.5 or swing[1]>2.5 or others[:,2].min()<1.8:
            continue
        k=f"G{1+len(mounts):02}"
        mounts[k]=[az,off];gt[k]=[round(x,6)for x in m[:2]]
        info[k]=dict(scan_variation=swing.tolist(),gap=float(others[:,2].min()))
    return mounts,gt,info


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("ply", type=Path)
    args = parser.parse_args()
    folder = Path(__file__).resolve().parent
    source = json.loads((folder / "source.json").read_text())
    assert hashlib.sha256(args.ply.read_bytes()).hexdigest() == source["laser"]["sha256"]
    grid = surface(args.ply)
    mounts, gt, detail = plan(grid)
    expected = json.loads((folder.parent / "tests/gt.json").read_text())
    rig = json.loads((folder.parent / "environment/assets/rig.json").read_text())
    assert len(mounts)==38 and mounts == rig["mounts"] and gt.keys() == expected.keys()
    assert np.allclose(list(gt.values()), list(expected.values()), atol=0.001, rtol=0)
    print(f"{len(gt)} reconstructed laser contacts agree")
    # Check coverage near the extra reconstruction reported in the README.
    # A zero here denotes an empty measurement cell in the unfiltered grid.
    x, y = 26.25, 6.75
    i, j = round(2*x+119.5), round(2*y+119.5)
    coverage = np.count_nonzero(grid[j-1:j+2, i-1:i+2])
    print(f"Nonzero cells near ({x}, {y}) mm before filtering: {coverage}/9")
