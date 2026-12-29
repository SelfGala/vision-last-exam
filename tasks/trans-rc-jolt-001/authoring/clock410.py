"""Reconstruct monotone sensor time and estimate one camera phase per recording."""
import cv2 as cv
import numpy as np


def sensor_time(t, offset):
    # Fit the approximately 1 kHz oscillator independently on each uninterrupted stretch.
    ok = np.flatnonzero(np.isfinite(t))
    dt = np.diff(t[ok]) - .001 * np.diff(ok)
    gaps = ok[1:][dt > .006]
    x = np.arange(len(t))
    fitted = np.empty_like(t, dtype=float)
    for part in np.split(x, gaps):
        idx = part[np.isfinite(t[part])]
        fitted[part] = np.polyval(np.polyfit(idx, t[idx], 1), part)
    assert np.all(np.diff(fitted) > 0)
    return fitted - fitted[0] - offset, gaps


def pairs(count, blocked):
    # Fixed 15-frame cadence. Neither exposure can be in a test burst.
    return [i for i in range(15, count - 2, 15) if i not in blocked and i + 1 not in blocked]


def phase(video, valid, times, gyro, camera):
    # Determine the remaining constant trigger phase from other adjacent frames.
    period = 1001 / 30000
    cap = cv.VideoCapture(str(video))
    K = np.asarray(camera["K"])
    center = np.asarray(camera["wc"])
    gamma = camera["lgamma"]

    def rays(uv):
        xy = (uv - K[:2, 2]) / np.diag(K)[:2] - center
        r = np.maximum(1e-10, np.linalg.norm(xy, axis=1, keepdims=True))
        v = center + xy * np.tan(gamma*r) / (2*r*np.tan(gamma/2))
        q = np.c_[v, np.ones(len(v))]
        return q / np.linalg.norm(q, axis=1, keepdims=True)

    integrated = np.cumsum((gyro[1:] + gyro[:-1]) * np.diff(times)[:, None] * .5, axis=0)
    integrated = np.vstack([np.zeros(3), integrated])
    lags = np.arange(-32, 33)

    def samples(f, uv):
        t = f*period + (uv[:, 1]+.5) / 1080 * camera["readout"] + lags[:, None]*.001
        return np.stack([np.interp(t, times, w) for w in integrated.T], axis=-1)

    curves = []
    cv.setNumThreads(1)
    for f in range(max(valid)+2):
        assert cap.grab()
        if f not in valid and f-1 not in valid:
            continue
        ok, bgr = cap.retrieve()
        assert ok
        gray = cv.resize(cv.cvtColor(bgr, cv.COLOR_BGR2GRAY), (576, 324), interpolation=cv.INTER_AREA)
        if f in valid:
            first = gray
            continue
        x = cv.goodFeaturesToTrack(first, 280, .005, 10)
        y, m, _ = cv.calcOpticalFlowPyrLK(first, gray, x, None)
        z, n, _ = cv.calcOpticalFlowPyrLK(gray, first, y, None)
        active = (m & n).ravel().astype(bool) & (np.linalg.norm(z[:, 0]-x[:, 0], axis=1) < .8)
        a, b = [(q[active, 0]+.5)*(1920/576)-.5 for q in (x, y)]
        X, Y = rays(a), rays(b)
        r = samples(f, b) - samples(f-1, a)
        m = (X+Y)*.5
        err = 870 * (Y-X-np.cross(m, r))
        # Under translation, residual flows share a plane constraint per ray.
        planes = np.cross(m, err)
        weights = 1 / (4 + np.sum(err**2, axis=2))
        for _ in range(3):
            cov = planes.transpose(0, 2, 1) @ (planes * weights[..., None])
            t = np.linalg.eigh(cov)[1][:, :, 0]
            scale = np.maximum(.03, 1-(t@m.T)**2)
            side = np.einsum("bij,bj->bi", planes, t)**2 / scale
            weights = 1 / (scale * (1.5 + side))
        curves.append(np.log1p(side).mean(1))
    cap.release()
    return int(lags[np.mean(curves, axis=0).argmin()])
