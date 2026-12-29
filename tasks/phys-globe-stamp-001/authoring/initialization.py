"""Replay the blind solver after rim and stand fitting, with one input ablated.

The saved centres, yaw and approximate map readings come from the blind run.
Both fits recompute the same texture scores from the 61 released photographs.
Only the last scoring step reads the sensor directions.
"""
import argparse
import json
from pathlib import Path

import cv2 as cv
import numpy as np
from scipy.fft import irfft, rfft
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as R

from controls import compare
from witness import ASSETS, unit, wrap

HERE = Path(__file__).resolve().parent


def observations():
    rig = json.loads((ASSETS / "camera.json").read_text())
    K, D = np.array(rig["K"]), np.array(rig["distortion"])
    K[1, 2] -= 48
    data = json.loads((HERE / "readings.json").read_text())
    keys = list(data)
    refs = np.array([keys.index(k[0] + "_start") for k in keys])
    basis, crops = [], []
    lat, lon = np.deg2rad(np.mgrid[-132:132, -180:180] / 2.)
    normals = np.stack([np.cos(lat)*np.sin(lon), np.sin(lat), np.cos(lat)*np.cos(lon)], -1)
    up = unit(np.asarray(rig["takes"]["B"]["table_up"]))
    for k, record in data.items():
        pole = unit(np.array(rig["takes"][k[0]]["lower_pole"]))
        east = unit(np.cross([0, 0, -1], pole))
        yaw = R.from_rotvec(up * record["yaw_rad"]).as_matrix()
        basis.append(np.stack([east, pole, np.cross(pole, east)]) @ yaw.T)
        centre = np.array(record["centre"])
        N = normals @ basis[-1]
        front = (-N @ centre - 1) / np.linalg.norm(centre + N, axis=-1)
        uv = cv.projectPoints((centre+N).reshape(-1, 3), np.zeros(3), np.zeros(3), K, D)[0]
        photo = cv.imread(str(ASSETS / k[0] / (k+".jpg")))
        crop = cv.remap(photo, uv.reshape(*lat.shape, 2).astype("f"), None, cv.INTER_LINEAR)
        crops.append(features(crop, front, k.startswith("C")))
    return keys, refs, np.array(basis), np.stack(crops), np.array([data[k]["read_deg"] for k in keys], float)


def features(image, front, dim):
    def blur(x, s):
        return cv.GaussianBlur(x, (0, 0), s)
    b, g, r = image.astype("f").transpose(2, 0, 1)
    lum = (r+g+b)/3
    if dim:
        weight = np.clip((lum-1)/10, 0, 1) * np.clip((88-lum)/35, 0, 1)
        land = np.tanh(((r-b)/(lum+6)-.02)*1.8)
        v = np.log(lum+12)
        detail = np.tanh((blur(v, 1.4) - blur(v, 5))*8)
        chrom = np.tanh((blur(land, 2) - blur(land, 10))*2.5)
    else:
        skin = blur((r-g)/(lum+1), 2)
        weight = np.clip((.092-skin)*27, 0, 1)*np.clip((250-lum)*.04, 0, 1)*np.clip((lum-15)/30, 0, 1)
        land = np.tanh(((r-b)/(lum+1)+.14)*3)
        v = np.log(lum+5)
        detail = np.tanh((blur(v, .72) - blur(v, 3))*10)
        chrom = np.tanh((blur(land, 1) - blur(land, 8))*1.6)
    weight = weight * np.clip((front-.21)*2.5, 0, 1)
    weight[127:138] *= .4
    return np.array([weight, land, chrom, detail], np.float32)


def pair_scores(crops):
    w = crops[:, 0]
    channels = crops.transpose(1, 0, 2, 3)[1:]
    terms = np.stack([w] + [w*x for x in channels] + [w*x*x for x in channels])
    freq = rfft(terms, n=720, axis=-1)
    scores = np.zeros((len(w), len(w), 720), np.float32)

    def cc(a, b):
        return irfft((a*b).sum(-2), axis=-1)

    for i in range(len(w)-1):
        a, b = freq[:, i:i+1], np.conj(freq[:, i+1:])
        overlap = np.clip(cc(a[0], b[0])/4500, 0, 1)**.45
        for k, factor in enumerate((.28, .42, .30), 1):
            mag = cc(a[0], b[k+3]) + cc(a[k+3], b[0])
            corr = cc(a[k], b[k])*2/np.maximum(mag, 500)
            scores[i, i+1:] += np.maximum(0, corr)*factor*overlap
    return scores


def fit(guess, scores, keys):
    x = guess.copy()
    for width in (28, 17, 10, 7, 6):
        pairs = []
        for i in range(len(x)):
            for j in range(i+1, len(x)):
                centre = wrap(x[j]-x[i])
                if abs(centre) > 105:
                    continue
                grid = np.arange(round((centre-width)*2), round((centre+width)*2)+1)
                row = scores[i, j]
                idx = grid[row[grid % 720].argmax()]
                p, q, r = row[(idx+np.arange(-1, 2)) % 720]
                if q < .13:
                    continue
                shift = (idx+np.clip((p-r)/2/(p+r-2*q+1e-7), -.5, .5))/2
                sharp = q - np.mean(row[(idx+np.array([-7, 7])) % 720])
                weight = q**1.5 * sharp**.5 if sharp > 0 else 0
                if keys[i][0] == keys[j][0] == "C":
                    weight *= .8
                pairs.append((i, j, shift, weight))
        i, j, shift, w = np.array(pairs).T
        i, j = i.astype(int), j.astype(int)

        def objective(z):
            res = wrap(z[j]-z[i]-shift)
            return np.r_[w*np.arcsinh(res/max(1, width/6)), z[0]-guess[0]]

        x = least_squares(objective, x).x
    return x


def refine(x, keys, crops):
    # Fit small remaining 3D rotations from local flow in the longitude charts.
    def point(p, i):
        y, z = np.deg2rad((p/2 - [90, 66]) + [x[i], 0]).T
        return np.stack([np.cos(z)*np.sin(y), np.sin(z), np.cos(z)*np.cos(y)], -1)

    def weight(i, p):
        a, b = p.astype(int).T
        return crops[i, 0, b.clip(0, 263), a.clip(0, 359)]

    views = [np.uint8(np.clip(np.stack([128+80*l, 125+100*c, 128+110*d], -1), 0, 255))
             for _, l, c, d in crops]
    points = np.mgrid[15:345:9, 18:250:9].reshape(2, -1).T.astype("f").copy()
    matches = []
    for i, img in enumerate(views):
        for j in range(i):
            d = wrap(x[j]-x[i])
            if abs(d) > 92:
                continue
            same = keys[i][0] == keys[j][0]
            init = points-np.float32([d*2, 0])
            ok = (weight(i, points) > .7) & (weight(j, init) > .7) & (init[:, 0] > 15) & (init[:, 0] < 345)
            if ok.sum() < 20:
                continue
            p = points[ok]
            q, st, err = cv.calcOpticalFlowPyrLK(img, views[j], p, init[ok],
                                                winSize=(17, 17), maxLevel=0, flags=cv.OPTFLOW_USE_INITIAL_FLOW)
            dist = np.linalg.norm(q-init[ok], axis=1)
            keep = st.ravel().astype(bool) & (dist < 7) & (err.ravel() < (35 if same else 50))
            if keep.sum() < 9:
                continue
            a, b = point(p[keep], i), point(q[keep], j)
            r = (a+b)/2
            A = np.eye(3) - r[:, :, None]*r[:, None, :]
            rhs = np.rad2deg(np.cross(a, b))
            w = np.exp(-(err[keep].ravel()/23.)**2)
            if not same:
                w *= .45
            matches.append((i, j, A, rhs, w))

    z = np.zeros((len(keys), 3))
    for it in range(6):
        M = np.zeros((len(keys), 3, len(keys), 3))
        Y = np.zeros_like(z)
        for i, j, A, rhs, w in matches:
            err = A @ (z[i]-z[j]) - rhs
            v = w/(1+(np.linalg.norm(err, axis=1)/max(.65, 2/(1+it)))**2)
            B = (A*v[:, None, None]).sum(0)
            d = (rhs*v[:, None]).sum(0)
            M[i, :, j, :] -= B
            M[j, :, i, :] -= B
            M[i, :, i, :] += B
            M[j, :, j, :] += B
            Y[i] += d
            Y[j] -= d
        z = np.linalg.solve(M.reshape(Y.size, Y.size) + np.eye(Y.size)*1e-5, Y.ravel()).reshape(z.shape)
    return R.from_rotvec(-np.deg2rad(z)).as_matrix()


def run():
    cv.setNumThreads(1)
    keys, refs, basis, crops, readings = observations()
    scores = pair_scores(crops)

    def poses(x):
        turn = R.from_rotvec(-np.deg2rad(x)[:, None]*[0, 1, 0]).as_matrix()
        return basis.transpose(0, 2, 1) @ turn

    def directions(E):
        return (E @ E[refs, 2, :, None]).reshape(-1, 3)

    def answer(v):
        return {k: a.round(8).tolist() for i, (k, a) in enumerate(zip(keys, v)) if refs[i] != i}

    predictions = {"readings_only": answer(directions(poses(readings)))}
    settings = [("flat", np.zeros_like(readings)), ("starts", readings[refs]), ("visual", readings)]
    for label, initial in settings:
        x = fit(initial, scores, keys)
        E = poses(x)
        raw = directions(E)
        refined = directions(E @ refine(x, keys, crops))
        predictions[label+"_fit"] = answer(raw)
        predictions[label+"_blend"] = answer(unit(raw*.55 + refined*.45))
    truth = json.loads((HERE.parent / "tests/gt.json").read_text())
    saved = json.loads((HERE/"visual.json").read_text())
    summary = {name: compare(pred, truth) for name, pred in predictions.items()}
    diff = [np.abs(np.subtract(saved[k], predictions["visual_blend"][k])).max() for k in saved]
    summary["replay_vs_blind"] = compare(predictions["visual_blend"], saved)
    summary["replay_vs_blind"]["max_component_difference"] = float(max(diff))
    for name in ("flat_blend", "starts_blend", "visual_blend"):
        def error(k):
            a = unit(np.array(predictions[name][k]))
            b = unit(np.array(truth[k]))
            return round(float(np.degrees(np.arccos(np.clip(a @ b, -1, 1)))), 5)
        summary[name]["errors_deg"] = {k: error(k) for k in truth}
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    stats = run()
    args.output.write_text(json.dumps(stats, indent=2)+"\n", encoding="utf-8")
    for k, v in stats.items():
        print(k, v["correct"], v["by_take"], "max", v["max_deg"], "RMS", v["rms_deg"])
