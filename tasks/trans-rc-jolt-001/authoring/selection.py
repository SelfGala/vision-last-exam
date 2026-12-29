"""The sampling rule reads only the run length and calibrated inertial series."""
import hashlib
import numpy as np


def select(times, rates, count, name):
    # Complete 30-frame blocks, leaving a second at each end for setup.
    first = np.arange(30, count - 59, 30)
    starts = first[:, None] + np.arange(26)
    phases = np.arange(5)[:, None] * (1001 / 30000) + np.array([.004, .020, .036])
    # Excitation is the RMS difference of consecutive integrated rotations.
    sample = starts[:, :, None, None] * (1001 / 30000) + phases
    angle = np.cumsum(np.diff(times)[:, None] * (rates[1:] + rates[:-1]) / 2, axis=0)
    angle = np.vstack((np.zeros(3), angle))
    path = np.stack([np.interp(sample, times, row) for row in angle.T], axis=-1)
    bends = np.diff(path, n=2, axis=2)
    strength = np.sqrt(np.mean(np.sum(bends**2, axis=-1), axis=(2, 3)))

    def priority(i):
        return hashlib.sha256(f"burst-v1/{name}/{i}".encode()).digest()

    result = []
    for frames, values in zip(starts, strength):
        eligible = [(int(i), float(v)) for i, v in zip(frames, values) if v >= .003]
        if eligible:
            result.append(min(eligible, key=lambda pair: priority(pair[0])))
    return result
