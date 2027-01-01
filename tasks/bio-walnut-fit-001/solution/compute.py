"""Reassemble loose CT fragments using only the prompt's PNGs."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import os
import json

import cv2 as cv
import numpy as np
from scipy.optimize import Bounds, LinearConstraint, linprog, milp
from scipy.sparse import csc_matrix

cv.setNumThreads(1)


def load(folder):
    paths = sorted(folder.glob("*.png"))
    pages = [cv.imread(str(p), cv.IMREAD_GRAYSCALE) for p in paths]
    return [p.stem for p in paths], np.stack([np.stack(np.hsplit(a, 3), -1) for a in pages])


def trace(view):
    """Locate the same straight cut in all three panels at subpixel precision."""
    traces = []
    for z in range(3):
        im = view[:, :, z].astype(float)
        for axis in range(2):
            v = im if axis == 0 else im.T
            y, x = np.nonzero((v[:,1:] >= 65) != (v[:,:-1] >= 65))
            t = x + (65.-v[y,x])/(v[y,x+1]-v[y,x])
            traces.append(np.stack([t,y] if axis == 0 else [y,t],-1))
    border = np.concatenate(traces) - 125.
    hull = cv.convexHull(border.astype("f"))[:, 0]
    angles = np.arange(0, 360, .5)
    normals = np.array([np.cos(np.deg2rad(angles)),np.sin(np.deg2rad(angles))])
    offsets = (hull @ normals).min(0)
    distances = border @ normals - offsets
    # Weight each arc by its length instead of the number of grid crossings.
    peak = ((np.maximum(0, 1-distances/.8))**2).sum(0) / np.abs(normals).sum(0)
    # Prefer a long common tangent close to the fragment's centre of mass.
    # More distant tangents typically trace the curved outer boundary.
    peak = peak / np.square(np.maximum(1., -offsets))
    i = peak.argmax()
    return angles[i], offsets[i]


def cut(view):
    angle, distance = trace(view)
    y, x, _ = np.nonzero(view >= 65)
    trans = cv.getRotationMatrix2D((125., 125.), float(angle), 1.)
    # Put the cut at x=125, restoring half of the 0.8 mm missing strip.
    trans[0, 2] += 2.0 - distance
    trans[1, 2] += 125 - trans[1] @ [x.mean(), y.mean(), 1.]
    aligned = cv.warpAffine((view >= 65).astype("f"), trans, (251, 251))
    return angle, distance, aligned


def shell_cost(pic):
    fields = []
    for view in pic.transpose(2, 0, 1):
        wall = (view >= 45).astype("uint8")
        hull = np.zeros_like(wall)
        cv.fillConvexPoly(hull, cv.convexHull(cv.findNonZero(wall)), 1)
        fields.append(wall + .5 * (1 - hull))
    return np.stack(fields, -1).astype("f")


def grid(volume, scale):
    m = round(125 * scale)
    t = np.array([[scale, 0., m-125*scale], [0., scale, m-125*scale]])
    low = cv.GaussianBlur(volume, (0, 0), .34/scale)
    return cv.warpAffine(low, t, (2*m+1, 2*m+1))


def table(shells, aligned, scale=.5, step=3, bound=16, jobs=4):
    """Keep the offset normal to the cut. Minimize over slides along it."""
    m = round(125*scale)
    sr = int(np.ceil(scale*bound))
    n = 2*sr + 1
    angles = np.arange(0, 360, step)
    assert 180 % step == 0
    # One canonical piece and its physical turnover, with a shared transform
    # across all three sections. Use the occupied extent to bound correlation.
    volumes = [grid(p, scale) for p in aligned]
    yy, xx = np.nonzero(np.max(volumes, axis=(0, 3)) > 0)
    lo, hi = xx.min()-m, xx.max()-m
    h = int(max(abs(yy-m)))
    kernels = []
    for p in volumes:
        q = p[m-h:m+h+1, m+lo:m+hi+1]
        kernels.extend([np.ascontiguousarray(q), np.ascontiguousarray(q[::-1, :, ::-1])])
    costs = np.empty((len(shells), len(angles), n, len(kernels)), "f")
    slides = np.empty(costs.shape, np.uint8)

    def one(i):
        field = grid(shell_cost(shells[i]), scale)
        maps = np.empty((len(kernels), n, n), "f")
        for j, a in enumerate(angles):
            trans = cv.getRotationMatrix2D((m, m), float(a), 1.)
            trans[:, 2] += [-m-lo+sr, -m+h+sr]
            window = cv.warpAffine(field, trans, (int(hi-lo+n), 2*h+n),
                                   borderValue=(.5, .5, .5))
            for k, pattern in enumerate(kernels):
                cv.matchTemplate(window, pattern, cv.TM_CCORR, maps[k])
            costs[i, j] = maps.min(1).T
            slides[i, j] = maps.argmin(1).T
    with ThreadPoolExecutor(jobs) as pool:
        list(pool.map(one, range(len(shells))))
    shape = (*costs.shape[:3], len(aligned), 2)
    return costs.reshape(shape), slides.reshape(shape)


def pairscores(costs):
    """Require one cut plane. Reversing the inward normal reverses its offset."""
    n, h, _, k = costs.shape
    left, right = np.triu_indices(k, 1)
    score = np.empty((n, len(left)), "f")
    place = np.empty(score.shape, int)
    for s in range(n):
        a = costs[s].reshape(-1, k)
        b = np.roll(costs[s, :, ::-1], h//2, axis=0).reshape(-1, k)
        joint = a.T[left] + b.T[right]
        place[s] = np.argmin(joint, axis=1)
        score[s] = joint[np.arange(len(left)), place[s]]
    return score, left, right, place


def incidence(n, left, right):
    """One column consumes a shell and two distinct pieces."""
    i, j = np.indices((n, len(left))).reshape(2, -1)
    m = len(i)
    return csc_matrix((np.ones(3*m), (np.r_[i, n+left[j], n+right[j]],
                       np.tile(np.arange(m), 3))), shape=(3*n, m))


def assign(score, left, right):
    n = len(score)
    a = incidence(n, left, right)
    cost = score.ravel().astype(float)
    opt = linprog(cost, A_eq=a, b_eq=np.ones(n*3), bounds=(0,None), method="highs")
    if not opt.success or np.max(abs(opt.x - opt.x.round())) > 1e-6:
        opt = milp(cost, integrality=1, constraints=LinearConstraint(a,1,1),
                   bounds=Bounds(0,1), options={"mip_rel_gap":1e-10})
    if not opt.success:
        raise ValueError(opt.message)
    active = np.flatnonzero(opt.x > .5)
    assert len(active) == n and np.all(a[:,active] @ np.ones(n) == 1)
    return active % score.shape[1]

def annular_sum(distances, values, bins=179):
    """Accumulate a locally linear radial profile at one-pixel radial intervals."""
    lo = np.floor(distances).astype(int).ravel()
    t = distances.ravel()-lo
    gray = values.ravel().astype(float)
    return (np.bincount(lo, gray*(1.-t), minlength=bins) +
            np.bincount(lo+1, gray*t, minlength=bins))


def rings(profile, shells, pieces, normals, offsets, turns, slides, left, right, loc):
    """Sum over all heights before integrating on circles. Global rotation cancels."""
    h, n = slides.shape[1:3]
    # Two source pixels per search step. The sum over three panels is
    # invariant to reversing their order and spinning the pair as a unit.
    steps = (np.arange(n) - n//2) * 2
    yx = np.arange(251)-125
    r = np.hypot(yx[:,None],yx)
    observed = profile.astype(float)*16.
    gap = np.stack([observed[i] - annular_sum(r, pic.sum(2)) for i,pic in enumerate(shells)])
    rays = np.empty((len(pieces), n, n, profile.shape[1]), "f")
    for i, (page, angle) in enumerate(zip(pieces, normals)):
        y, x, _ = np.nonzero(page >= 65)
        co, si = np.cos(np.deg2rad(angle)), np.sin(np.deg2rad(angle))
        total = page.sum(2).astype(float)
        row, col = np.nonzero(total)
        weights = total[row,col]
        u = (col-125)*co + (row-125)*si - offsets[i] + 2.
        v = -(col-x.mean())*si + (row-y.mean())*co
        for ix, sx in enumerate(steps):
            for iy, sy in enumerate(steps):
                radius = np.hypot(u+sx, v+sy)
                rays[i,ix,iy] = annular_sum(radius,weights)
    score = np.empty(loc.shape, float)
    for i in range(len(shells)):
        a,x = np.divmod(loc[i], n)
        residual = np.broadcast_to(gap[i],(len(left),rays.shape[-1])).copy()
        for k,j,col in ((left,a,x),(right,(a+h//2)%h,n-1-x)):
            flip = turns[i,j,col,k]
            y = slides[i,j,col,k,flip].astype(int)
            # A vertical reflection reverses the slide along the plane.
            residual -= rays[k,col,np.where(flip, n-1-y, y)]
        # Express a sample in nominal kernel pixels. The constant cancels
        # when normalizing by the median residual across all candidate triples.
        score[i] = np.square(residual / 144).mean(1)
    return score


def evaluate_geometry(root):
    shells, a = load(root / "shells")
    pieces, b = load(root / "pieces")
    measured = cv.imread(str(root / "profiles.png"), cv.IMREAD_UNCHANGED)
    normals, offsets, aligned = zip(*(cut(v) for v in b))
    volume, slides = table(a, aligned)
    turns = volume.argmin(-1)
    collision, left, right, loc = pairscores(volume.min(-1))
    radial = rings(measured, a, b, normals, offsets, turns, slides, left, right, loc)
    return dict(shells=shells, pieces=pieces, normals=np.array(normals),
                turns=turns, offsets=np.array(offsets), volume=volume,
                left=left, right=right, loc=loc, collision=collision, radial=radial)


def combined(data, weight=1.):
    # Use the whole pool of proposed fits to set units. No reference poses enter.
    c, p = data["collision"], data["radial"]
    return c.astype(float)/np.median(c) + weight*p/np.median(p)


def placements(data, active):
    turns = data["turns"]
    _, h, nx, _ = turns.shape
    answer = {}
    for i, pair in enumerate(active):
        a, x = divmod(int(data["loc"][i, pair]), nx)
        for k, angle, col in ((data["left"][pair], a, x),
                              (data["right"][pair], (a+h//2) % h, nx-1-x)):
            flag = int(turns[i, angle, col, k])
            # F R(alpha) = R(-alpha) F for an in-panel vertical reflection.
            yaw = angle*360/h - (1-2*flag)*data["normals"][k]
            answer[str(data["pieces"][k])] = [str(data["shells"][i]), flag, float(yaw % 360)]
    return answer


def solve(root):
    data = evaluate_geometry(root)
    chosen = assign(combined(data), data["left"], data["right"])
    return placements(data, chosen)


if __name__ == "__main__":
    root = Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace"))
    answer = solve(root)
    (root / "answer.json").write_text(json.dumps(answer, sort_keys=True) + "\n",
                                       encoding="utf-8")
