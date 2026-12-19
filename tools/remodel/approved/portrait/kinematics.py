"""Offline local-space poses for the R01–03 shared school rig.

Leave clip names, durations, channels and key counts intact. Each
operation sees the previous edits, including edits in the same pass.
"""

import numpy as np
from clearance import Rig
from scipy.spatial.transform import Rotation

from .sportswear import partslist
from .waist import cutline
from .xu_action import pending


def rot(v):
    return Rotation.from_euler("xyz", v, degrees=True).as_matrix()


def eul(v):
    return Rotation.from_matrix(v).as_euler("xyz", degrees=True)


class AnimationView:
    def __init__(self, actor):
        self.doc = actor.doc
        self.actor = actor

    def accessor(self, index):
        return pending(self.actor, index)


class Motion:
    def __init__(self, actor, model):
        self.a = actor
        rig = self.rig = Rig(AnimationView(actor))
        self.model = model
        self.B = np.linalg.inv(rig.ibm)
        self.P = [
            (rig.joints.index(rig.parent[j]) if rig.parent.get(j) in rig.joints else -1)
            for j in rig.joints
        ]
        self.names = [actor.doc["nodes"][j]["name"] for j in rig.joints]
        expected = ["Hips", "Spine", "Chest", "Neck", "Head"]
        for side in "LR":
            expected.extend(
                bone + side
                for bone in (
                    "Clavicle",
                    "Arm",
                    "Elbow",
                    "Hand",
                    "Fingers",
                    "Thigh",
                    "Knee",
                    "Foot",
                    "Toe",
                )
            )
        if self.names != expected:
            raise ValueError("School rig order changed")
        # Ground support can transfer from the shoe to the trouser cuff
        # or jacket during the final part of a fall.
        p, _, _, u, _, b, g = partslist(actor, cutline(model))
        weights = np.zeros((len(u), len(self.B)))
        weights[b] = (np.eye(len(self.B))[p["JOINTS_0"]] * p["WEIGHTS_0"][:, :, None]).sum(1)
        self.soles = {}
        self.support = []
        for i, count in enumerate(np.bincount(g)):
            if count not in (4910, 5148, 3485, 717, 653):
                continue
            region = g == i
            v, w = u[region], weights[region]
            if count in (717, 653):
                self.soles[10 if v[:, 0].mean() > 0.0 else 19] = (v, w)
            ix = np.flatnonzero(w.max(0) > 1e-7)
            vc = np.c_[v, np.full(len(v), 1000.0)]
            self.support.append(
                (ix, (vc[:, None, :] * w[:, ix, None]).reshape(len(v), -1), count in (717, 653))
            )

    def low(self, m, soles=False):
        return min(
            (verts @ m[ix, 1].ravel()).min()
            for ix, verts, shoe in self.support
            if shoe or not soles
        )

    def local(self, clip, phase):
        c = next(c for c in self.a.doc["animations"] if c["name"] == clip)
        f = self.rig.pose(c, phase) @ self.B
        result = f.copy()
        for i, r in enumerate(self.P):
            if r >= 0:
                result[i] = np.linalg.inv(f[r]) @ f[i]
        return result

    def world(self, local):
        m = local.copy()
        for i, r in enumerate(self.P):
            if r >= 0:
                m[i] = m[r] @ local[i]
        return m @ self.rig.ibm

    def samples(self, name):
        return np.array([self.local(name, i / 16.0) for i in range(17)])

    def write(self, c, seq, include, torso=False):
        for ch in c["channels"]:
            k = ch["target"]
            bone = self.names.index(self.a.doc["nodes"][k["node"]]["name"])
            if bone not in include or (bone == 0 and k["path"] != "translation" and not torso):
                continue
            idx = c["samplers"][ch["sampler"]]["output"]
            orig = pending(self.a, idx)
            if len(orig) not in (2, 17):
                raise ValueError(c["name"] + " unexpected key count")
            m = seq[np.rint(np.linspace(0, 16, len(orig))).astype(int), bone]
            if k["path"] == "rotation":
                q = Rotation.from_matrix(m[:, :3, :3]).as_quat()
                q[(q * orig).sum(1) < 0] *= -1
                self.a.stream(idx, q)
            elif k["path"] == "translation":
                self.a.stream(idx, m[:, :3, 3])
