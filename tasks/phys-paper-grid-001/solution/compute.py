"""Measure the curved grid solely from the two normal-light views and the calibration."""
import json
import os
from pathlib import Path
from functools import lru_cache
import cv2 as cv
import numpy as np
from scipy.interpolate import interp1d
from scipy.optimize import least_squares
from scipy.ndimage import gaussian_filter1d
from scipy.spatial.distance import cdist
from scipy.sparse import csr_matrix, eye, kron
from scipy.sparse.linalg import spsolve


def matrix(m, n, edges):
    """Operator for the differences between neighbouring grid sites."""
    I = np.arange(m * n).reshape(m, n)
    out = []
    for d, h in edges:
        ok = (slice(max(0, -d), min(m, m - d)), slice(max(0, -h), min(n, n - h)))
        p = I[ok].ravel()
        out.append(np.array([p, p + d * n + h]))
    ix = np.hstack(out)
    r = len(ix[0])
    return csr_matrix((np.tile([-1.0, 1.0], r), (np.repeat(np.arange(r), 2), ix.T.ravel())), shape=(r, n * m))


@lru_cache(None)
def ops(m, n):
    """Cache the stretch and bend operators for the sheet lattice."""
    L = matrix(m, n, [(1, 0), (0, 1), (1, 1), (1, -1)])
    B = []
    I = eye(m * n).toarray().reshape(m, n, -1)
    for a, b in [(1, 0), (0, 1), (1, 1), (-1, 1)]:
        p, q = np.mgrid[abs(a):m - abs(a), abs(b):n - abs(b)]
        B.append((I[p + a, q + b] + I[p - a, q - b] - 2 * I[p, q]).reshape(-1, n * m) / (a * a + b * b))
    A = csr_matrix(np.vstack(B))
    return L, A


def detect(im, scale=.5, thresh=(23, 16, 11, 8)):
    """Trace the three visible parts of the border in the stored orientation."""
    s = scale
    h, w = im.shape
    U = cv.morphologyEx(im, cv.MORPH_BLACKHAT, cv.getStructuringElement(2, (9, 9)))

    def find():
        for t in thresh:
            d = cv.morphologyEx((U > t).astype('uint8'), cv.MORPH_CLOSE, cv.getStructuringElement(2, (7, 7)))
            # Close only at the crop boundary to label the enclosed region.
            d[:, -2:] = 1
            cn = cv.findContours(d, cv.RETR_LIST, cv.CHAIN_APPROX_NONE)[0]
            for y in sorted(cn, key=cv.contourArea, reverse=True):
                if cv.contourArea(y, oriented=True) > h * w * .09 and y[:,0,0].max() >= w-5:
                    return y[:, 0].astype(float)
        raise ValueError('contour missing')
    y = find()
    z = gaussian_filter1d(y, 2, mode='wrap', axis=0)
    center = y.mean(0)
    dt = np.roll(z, -round(29 * s), 0) - z
    dt /= np.linalg.norm(dt, axis=1, keepdims=True)
    dt1 = np.roll(dt, round(29 * s), 0)
    turn = 1 - np.sum(dt * dt1, 1)
    corners = []
    for k in [(-1, -1), (1, -1), (1, 1), (-1, 1)]:
        d = (z - center) * k
        mask = (z[:, 0] >= w-8) if k[0] == 1 else (d[:, 0] > .12*d[:,0].max())
        mask &= d[:, 1] > .12*d[:,1].max()
        idx = np.argmax(turn - 99 * ~mask)
        corners.append(idx)
    edges = []
    for a, b in zip(corners, corners[1:] + corners[:1]):
        if len(edges) == 1:
            edges.append(np.linspace(z[a], z[b], 101))
            continue
        p = z[np.arange(a, b + (b < a) * len(y) + 1) % len(y)]
        if len(p) < 28:
            raise ValueError('edge too short')
        t = np.linspace(0, 1, 101)
        path = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
        base = interp1d(path / path[-1], p, axis=0)(t)
        for _ in range(2):
            delta = np.gradient(base, axis=0)
            normal = delta[:, ::-1] * [1, -1]
            normal /= np.linalg.norm(normal, axis=1, keepdims=True)
            u = np.arange(-1.75, 5.01, 0.25) if _ == 0 else np.arange(-2.0, 2.01, 0.25)
            q = base[:, None] + normal[:, None] * u[:, None]
            pulse = cv.remap(U, q[:, :, 0].astype('f'), q[:, :, 1].astype('f'), cv.INTER_LINEAR).astype(float)
            wt = np.maximum(pulse - pulse.max(1, keepdims=True) * 0.2, 0) ** 1.5
            obs = base + normal * (wt @ u / np.maximum(wt.sum(1), 1))[:, None]
            good = (pulse.max(1) > 10) & (t > 0.04) & (t < 0.96)
            residual = obs - base
            fit = np.polynomial.chebyshev.chebvander(t * 2 - 1, 5)
            base = base + fit @ np.linalg.lstsq(fit[good], residual[good], rcond=None)[0]
        fit = np.polynomial.chebyshev.chebvander(t * 2 - 1, 6)
        for _ in range(3):
            q = fit @ np.linalg.lstsq(fit[good], obs[good], rcond=None)[0]
            good &= np.linalg.norm(obs - q, axis=1) < 2.0
        edges.append(q)
    for i in (0, 3):
        p = edges[i]
        q = edges[i - 1]
        d = p[2] - p[0]
        f = q[-3] - q[-1]
        J = np.column_stack([d, f])
        u = np.linalg.solve(J, q[-1] - p[0])
        p[0] = q[-1] = p[0] + u[0] * d

    def resample(e):
        l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(e, axis=0), axis=1))]
        return interp1d(l / l[-1], e, axis=0)(np.linspace(0, 1, 301))
    return [resample(e) for e in edges]


def rays(X, P):
    r = X @ P[:, :3].T + P[:, 3]
    uv = r[:, :2] / r[:, 2:]
    J = (P[None, :2, :3] - uv[:, :, None] * P[2, None, :3]) / r[:, 2, None, None]
    return (uv, J)


def geometry(E, Ps, rest, dxy, initial, limits, marks, shift, wt=.35, b=.24, w=.03, sweeps=65, corner=.55):
    """Fit image contours, preserve edge and diagonal lengths, and penalize bending."""
    E = [[q + u for q in e] for e, u in zip(E, dxy)]
    V = initial.copy().reshape(-1, 3)
    m, n = rest.shape[:2]
    L, A = ops(m, n)
    length = np.linalg.norm(L @ rest.reshape(-1, 3), axis=1)
    H = kron(L, eye(3)).tocsr()
    D = kron(A.T @ A * w * w, eye(3)).tocsr()
    row = np.repeat(np.arange(len(length)), 3)
    col = np.arange(3 * len(length))
    z = eye(3 * n * m)
    pp = np.arange(n * m).reshape(m, n)
    orders = [pp[0], pp[:, -1], pp[-1, ::-1], pp[::-1, 0]]
    inside = [pp[1], pp[:, -2], pp[-2, ::-1], pp[::-1, 1]]
    SI = np.concatenate(orders)
    si = np.repeat(SI, 9) * 3 + np.tile(np.repeat(np.arange(3), 3), len(SI))
    sj = np.repeat(SI, 9) * 3 + np.tile(np.tile(np.arange(3), 3), len(SI))
    for it in range(sweeps):
        G = np.zeros((len(SI), 3, 3))
        grad = np.zeros((len(SI), 3))
        for camera, (traces, proj) in enumerate(zip(E, Ps)):
            uv, J = rays(V[SI], proj)
            weights = []
            deltas = []
            for edge, (e, Pc) in enumerate(zip(traces, np.split(uv, [n, n + m, 2 * n + m]))):
                nearest = cdist(Pc, e).argmin(1)
                nearest[[0, -1]] = [0, len(e) - 1]
                pt = e[nearest]
                delta_image = Pc - pt
                deltas.append(delta_image)
                tg = np.gradient(e, axis=0)[nearest]
                tg = tg / np.linalg.norm(tg, axis=1, keepdims=True)
                W = np.eye(2) - tg[:, :, None] * tg[:, None, :]
                W[[0, -1]] = corner * np.eye(2)
                # Only observed parts constrain the projection. Neither crop edge is ink.
                if edge == (1 if camera == 0 else 3):
                    W[:] = 0
                elif edge in (0, 2):
                    visible = Pc[:, 0] < limits[0]-4 if camera == 0 else Pc[:, 0] > limits[1]+4
                    W[~visible] = 0
                residual = np.einsum('ijk,ik->ij', W, Pc - pt)
                W /= np.maximum(1, np.linalg.norm(residual, axis=1)[:, None, None] / 1.25)
                if wt and it >= 8 and len(marks[camera][edge]):
                    # A border constrains distance across it. Its ticks locate material along it.
                    inner = rays(V[inside[edge]], proj)[0]
                    pred = Pc + shift[camera][edge] * (Pc - inner)
                    choices = marks[camera][edge] + dxy[camera]
                    dist = cdist(pred, choices)
                    use = dist.min(1) < 4.8
                    use[[0, -1]] = False
                    direction = tg[use]
                    error = pred[use] - choices[dist.argmin(1)[use]]
                    amount = np.sum(error * direction, axis=1)
                    along = wt / np.maximum(1, np.abs(amount) / .7)
                    correction = np.sum((error - delta_image[use]) * direction, axis=1)
                    delta_image[use] += correction[:, None] * direction
                    W[use] += along[:, None, None] * direction[:, :, None] * direction[:, None, :]
                weights.append(W)
            delta = np.vstack(deltas)
            W = np.vstack(weights)
            A = J.transpose(0, 2, 1) @ W * b ** 2
            G += A @ J
            grad += np.einsum('ijk,ik->ij', A, delta)
        d = L @ V
        dist = np.linalg.norm(d, axis=1)
        delta = dist - length
        J = csr_matrix(((d / dist[:, None]).ravel(), (row, col)), shape=(len(dist), len(row))) @ H
        g = J.T @ delta + D @ V.ravel()
        np.add.at(g.reshape(-1, 3), SI, grad)
        Q = csr_matrix((G.ravel(), (si, sj)), shape=D.shape)
        damp = 0.00001 + .007 * .7 ** it
        u = spsolve(J.T @ J + D + Q + damp * z, g)
        V -= u.reshape(-1, 3)
        if abs(u).max() < 0.0005:
            break
    return V.reshape(m, n, 3)


def tick_centers(im, edge):
    """Find the small marks just outside a dark edge. Return their subpixel centroids."""
    from scipy.signal import find_peaks
    normal = np.gradient(edge, axis=0)[:, ::-1] * [1, -1]
    normal /= np.maximum(np.linalg.norm(normal, axis=1, keepdims=True), 1e-6)
    radii = np.arange(2.4, 6.25, .25)
    grid = edge[:, None] + normal[:, None] * radii[:, None]
    dark = cv.morphologyEx(im, cv.MORPH_BLACKHAT, cv.getStructuringElement(2, (7, 7)))
    signals = cv.remap(dark, grid[:, :, 0].astype("f"), grid[:, :, 1].astype("f"), cv.INTER_LINEAR)
    score = signals.max(1).astype(float)
    length = np.linalg.norm(np.diff(edge, axis=0), axis=1).sum()
    peaks, _ = find_peaks(score, prominence=3, distance=max(1, 9*(len(edge)-1)/length))
    marks = []
    for k in peaks:
        pt = edge[k] + normal[k] * radii[signals[k].argmax()]
        x, y = np.round(pt).astype(int)
        if x < 2 or y < 2 or x+2 >= im.shape[1] or y+2 >= im.shape[0]:
            continue
        yy, xx = np.mgrid[y-2:y+3, x-2:x+3]
        outside = np.hypot(xx-edge[k, 0], yy-edge[k, 1]) > 2.45
        near = np.hypot(xx-pt[0], yy-pt[1]) < 2.05
        weight = np.maximum(0., dark[yy, xx].astype(float)-4) * outside * near
        if weight.sum() > 5:
            marks.append([(weight*xx).sum()/weight.sum(), (weight*yy).sum()/weight.sum()])
    return np.array(marks).reshape(-1, 2)


def tick_pitch(ref, ps, offsets, ticks):
    ratios = []
    for j, (P, bias) in enumerate(zip(ps, offsets)):
        uv = rays(ref.reshape(-1, 3), P)[0].reshape(ref.shape[:2] + (2,)) - bias
        values = []
        for e in range(4):
            def line(n):
                return (uv[n], uv[:, -1-n], uv[-1-n, ::-1], uv[::-1, n])[e][1:-1]
            base = line(0)
            step = base - line(1)
            candidates = ticks[j][0][e]
            if not len(candidates):
                values.append(0.)
                continue
            dist = cdist(base + .25*step, candidates)
            ok = dist.min(1) < 4
            d = candidates[dist.argmin(1)] - base
            t = np.gradient(base, axis=0)
            perp = t[:, ::-1] * [1, -1]
            ratio = np.sum(perp*d, axis=1) / np.sum(perp*step, axis=1)
            values.append(np.median(ratio[ok]) if ok.any() else .25)
        ratios.append(values)
    return ratios


def registration(ref, projections, curves):
    """Measure the printed rim's offset from the reference ink."""
    edges = [(0, slice(None)), (slice(None), -1),
             (-1, slice(None, None, -1)), (slice(None, None, -1), 0)]
    offsets = []
    for k, (P, cam) in enumerate(zip(projections, curves)):
        delta = []
        for j, (idx, trace) in enumerate(zip(edges, cam[0])):
            xy = rays(ref[idx], P)[0]
            nearest = cdist(xy, trace).argmin(1)
            normal = np.gradient(trace, axis=0)[nearest][:, ::-1] * [-1, 1]
            normal /= np.linalg.norm(normal, axis=1, keepdims=True)
            gap = np.sum((xy - trace[nearest]) * normal, axis=1)
            mask = (nearest > 8) & (nearest < len(trace)-9)
            delta.append(np.median(gap[mask]) if mask.any() else 0)
        top, right, bottom, left = delta
        offsets.append(np.array([left if k == 0 else -right, (top - bottom) / 2]))
    return offsets


def read_views(root):
    spec = json.loads((root / "calibration.json").read_text())
    ref = np.array(spec["reference_xyz"])
    projections, contours, limits, ticks = [], [], [], []
    names = ["reference"] + [f"Q{i:02d}" for i in range(1, 21)]
    for camera in ("A", "B"):
        P = np.array(spec["projection_matrices"][camera])
        data, dots = [], []
        for name in names:
            im = cv.imread(str(root / f"{name}_{camera}.png"), 0)
            trace = np.asarray(detect(im))
            if camera == "B":
                trace = np.array([im.shape[1]-1, im.shape[0]-1]) - np.roll(trace, 2, axis=0)
            original = cv.rotate(im, cv.ROTATE_180) if camera == "B" else im
            dots.append([tick_centers(original, e) if k != (1 if camera == "A" else 3)
                         else np.zeros((0, 2)) for k, e in enumerate(trace)])
            data.append(trace)
        if camera == "B":
            P[0] = (im.shape[1] - 1) * P[2] - P[0]
            P[1] = (im.shape[0] - 1) * P[2] - P[1]
        limits.append(im.shape[1] if camera=="A" else 0)
        projections.append(P)
        contours.append(data)
        ticks.append(dots)
    return ref, projections, np.asarray(contours), limits, ticks


def init(c, Q, ref, ps, off):
    """Fit one common plane to the four corners, two in each camera."""
    pts = np.stack([Q[0,0], Q[-1,0], Q[0,-1], Q[-1,-1]])
    goals = np.vstack([c[0,3,[-1,0]] + off[0], c[1,1,[0,-1]] + off[1]])

    def transform(x, y):
        return y @ cv.Rodrigues(x[:3])[0].T + x[3:]

    def residual(x):
        V = transform(x, pts)
        projected = np.vstack([rays(V[:2],ps[0])[0], rays(V[2:],ps[1])[0]])
        return (projected - goals).ravel()
    opt = least_squares(residual, np.r_[0,0,0,ref[0,0]], ftol=1e-6)
    return transform(opt.x, Q)


def rest_grid(ref):
    pitch = np.median(np.concatenate([
        np.linalg.norm(np.diff(ref, axis=i), axis=-1).ravel() for i in (0, 1)]))
    row, col = np.indices(ref.shape[:2])
    return np.stack([col, row, np.zeros_like(row)], axis=2) * pitch



def fit(v, **opts):
    ref, ps, curves, limits, ticks = v
    off = registration(ref, ps, curves)
    Q = rest_grid(ref)
    shift = tick_pitch(ref, ps, off, ticks)

    def cur(i):
        E = curves[:,i]
        X = init(E, Q, ref, ps, off)
        marks = [t[i] for t in ticks]
        # Fit the large bend first. Relax the bending penalty to resolve the local shape.
        broad = geometry(E, ps, Q, off, X, limits, marks, shift, w=.10, **opts)
        return geometry(E, ps, Q, off, broad, limits, marks, shift, w=.03, **opts)

    return np.stack([cur(i) for i in range(1, curves.shape[1])])


def points(sheets):
    return {f"Q{i:02d}_r{r}_c{c}": sheet[r, c].round(6).tolist()
            for i, sheet in enumerate(sheets, 1)
            for r in (3, 6, 9) for c in (3, 7, 11)}


def solve(root):
    return points(fit(read_views(root)))


if __name__ == "__main__":
    root = Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace"))
    (root / "answer.json").write_text(json.dumps(solve(root)) + "\n", encoding="utf-8")
