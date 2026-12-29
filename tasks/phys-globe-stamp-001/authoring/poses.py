"""Read the original RBO time series in the camera coordinate system."""
import csv
from collections import defaultdict
import io
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation as Rot, Slerp


def table(data):
    return list(csv.reader(io.StringIO(data.decode("utf-8"))))[1:]


def as_seconds(ns):
    return np.asarray([int(n) for n in ns], dtype=np.float64) * 1e-9


class Capture:
    def __init__(self, csvs):
        poses = defaultdict(list)
        for row in table(csvs["tf.csv"]):
            poses[row[4].lstrip("/")].append(row)
        self.pose = {}
        self.raw = {}
        for key, rows in poses.items():
            stamp = as_seconds([v[2] for v in rows])
            times, ids = np.unique(stamp, return_index=True)
            values = np.array([v[5:12] for v in rows], np.float64)[ids]
            xyz, rot = values[:, :3], Rot.from_quat(values[:, 3:])
            self.raw[key] = times, xyz, rot
            self.pose[key] = Slerp(times, rot)
        self.optical = Rot.identity()
        self.translation = np.zeros(3)
        for key in ("camera_link", "camera_rgb_frame", "camera_rgb_optical_frame"):
            _, trans, rot = self.raw[key]
            self.translation += self.optical.apply(trans[0])
            self.optical = self.optical * rot[0]
        self.camera = "AsusXtionCameraFrame"
        self.globe = "TransparentBoxWith4Markers"
        self.stand = "BlackEdge01With4Makers"
        self.lower = max(self.raw[k][0][0] for k in (self.camera, self.globe, self.stand))
        self.upper = min(self.raw[k][0][-1] for k in (self.camera, self.globe, self.stand))
        rows = table(csvs["camera_rgb_camera_info.csv"])
        self.stamps = as_seconds([v[2] for v in rows])
        self.bagtime = as_seconds([v[0] for v in rows])
        self.K = np.array(rows[0][12:21], np.float64).reshape(3, 3)
        self.D = np.array(rows[0][7:12], np.float64)
        joint = table(csvs["globe_joint_states.csv"])
        jt = as_seconds([v[2] for v in joint])
        self.joints = jt, np.unwrap(np.array([v[5] for v in joint], np.float64))

    def orientation(self, stamps, tag=None):
        assert np.all((stamps >= self.lower) & (stamps <= self.upper))
        cam = self.pose[self.camera](stamps) * self.optical
        return cam.inv() * self.pose[tag or self.globe](stamps)

    def position(self, stamps, tag, local):
        def point(object_name, offset):
            t, tr, _ = self.raw[object_name]
            pos = np.stack([np.interp(stamps, t, col) for col in tr.T], axis=1)
            return pos + self.pose[object_name](stamps).apply(offset)
        cam = self.pose[self.camera](stamps) * self.optical
        return cam.inv().apply(point(tag, local) - point(self.camera, self.translation))

    def consistency(self, stamps):
        # Cross-check the magnitude of relative globe rotation against the joint stream.
        relative = self.orientation(stamps, self.stand).inv() * self.orientation(stamps)
        q = np.interp(stamps, *self.joints)
        actual = (relative * relative[0].inv()).magnitude()
        expected = np.arccos(np.clip(np.cos(q - q[0]), -1., 1.))
        return np.degrees(np.abs(actual-expected))
