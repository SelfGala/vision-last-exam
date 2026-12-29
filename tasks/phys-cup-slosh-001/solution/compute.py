"""Reassemble two simultaneously recorded water strips and the XYZ command for each ride."""
import json
import os
from pathlib import Path

import cv2 as cv
import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import coo_matrix


def load(folder):
    def read_side(side):
        paths = sorted((folder / "strips").glob(side + "*.png"))
        sheets = np.array([cv.imread(str(f)) for f in paths])
        clips = sheets.reshape(len(paths), 3, 124, 8, 30, 3).transpose(0, 1, 3, 2, 4, 5)
        return [p.stem for p in paths], clips.reshape(len(paths), 24, 124, 30, 3)

    left, l = read_side("L")
    right, r = read_side("R")
    paths = sorted((folder / "motion").glob("*.csv"))
    tracks = [np.loadtxt(p, delimiter=",", skiprows=1) for p in paths]
    return left, right, [p.stem for p in paths], np.stack([l, r]), tracks


def measure(strips, level=110):
    # Find a bright-to-dark transition per column, with bounded influence for specular highlights.
    photo = strips[..., :2].mean(-1)
    edge = np.clip((photo - level) / 36, -1, 1).cumsum(-2).argmax(-2) + 1
    return np.median((96 - edge) / 2.8, axis=-1)


def mode(track, damping=.012, omega=18.9, vertical=True):
    # Integrate the two horizontal components. Vertical drive changes the restoring force.
    ts=np.arange(156)*1001/24000
    dt=.002
    t=np.arange(0.,max(ts[-1],track[-1,0])+.003,dt)
    acc=np.stack([np.interp(t,track[:,0],a,right=0.) for a in track[:,1:].T],axis=1)
    pos=np.zeros((len(t),2))
    vel=np.zeros(2)
    for j,(ax,ay,az) in enumerate(acc[:-1]):
        load=1.+(az/9.81 if vertical else 0.)
        drive=(42/9.81)*np.array([ax,ay])
        vel-=dt*(2*damping*omega*vel+omega**2*(load*pos[j]+drive))
        pos[j+1]=pos[j]+dt*vel
    return np.stack([np.interp(ts,t,z) for z in pos.T],-1)

def predict(tracks, damping=.012, omega=18.9, vertical=True):
    signals = np.array([mode(t, damping, omega, vertical) for t in tracks])
    return np.lib.stride_tricks.sliding_window_view(signals, 24, axis=1)


def residuals(y, wave, radius=.5, clip=True):
    # Surface at each half-radius station: signed transverse tilt plus
    # the higher of the front and back rims along its viewing chord.
    depth = abs(wave[:, :, 0]) * np.sqrt(1 - radius**2)
    tilt = radius * wave[:, :, 1]
    left, right = depth - tilt, depth + tilt
    if clip:
        left = np.clip(left, -10, 34)
        right = np.clip(right, -10, 34)
    return y[0][:, None, None, :] - left, y[1][:, None, None, :] - right


def costs(y, wave, radius=.5, clip=True, both=True):
    a, b = residuals(y, wave, radius, clip)
    # Both observations must agree at the SAME unknown starting frame.
    slope = np.log1p(((b[None] - a[:, None]) / 3)**2)
    if both:
        slope += np.log1p(((b[None] + a[:, None]) / 6)**2)
    return slope.mean(-1).min(-1)


def match(cost, forbidden=None):
    # Each triplet consumes exactly one left strip, right strip and command.
    n = len(cost)
    cells = np.indices(cost.shape).reshape(3, -1) + n * np.arange(3)[:, None]
    col = np.tile(np.arange(cost.size), 3)
    a = coo_matrix((np.ones(len(col)), (cells.ravel(), col)), shape=(3*n, cost.size)).tocsc()
    upper = np.ones_like(cost)
    if forbidden is not None:
        upper[forbidden] = 0
    fit = milp(cost.ravel(), integrality=1, bounds=Bounds(0, upper.ravel()),
               constraints=LinearConstraint(a, 1, 1), options={"mip_rel_gap": 0.})
    if not fit.success:
        raise RuntimeError(fit.message)
    return list(zip(*np.where(fit.x.reshape(cost.shape) > .5))), fit.fun


def answer(ids, selected):
    left, right, commands = ids
    return {strip: commands[k] for i, j, k in selected for strip in (left[i], right[j])}


def solve(folder):
    *ids, images, tracks = load(folder)
    selected, _ = match(costs(measure(images), predict(tracks)))
    return answer(ids, selected)


if __name__ == "__main__":
    workspace = Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace"))
    (workspace / "answer.json").write_text(json.dumps(solve(workspace)), encoding="utf-8")
