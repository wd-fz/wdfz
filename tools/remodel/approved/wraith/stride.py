"""Fit the 17 existing walk keys to the sole and the gait playback distance."""

import numpy as np
from clearance import Rig
from pupils.shape import unit
from scipy.spatial.transform import Rotation


def align(v, w):
    a = unit(v)
    b = unit(w)
    return Rotation.from_quat(unit(np.r_[np.cross(a, b), 1.0 + np.dot(a, b)]))


def ankle(sole, sign, k, stride, stance_clearance=None):
    pitch = [
        8.0,
        1.15,
        0.0,
        0.0,
        0.0,
        0.0,
        -1.22,
        -5.0,
        -14.0,
        -22.0,
        -27.0,
        -23.0,
        -13.0,
        -5.0,
        2.0,
        8.0,
    ][k]
    roll = Rotation.from_euler("X", pitch, degrees=True)
    q = roll.apply(sole)
    pivot = np.argmin(q[:, 1])
    height = [0.0] * 9 + [7.0, 28.0, 53.0, 74.0, 62.0, 39.0, 13.0]
    # World travels towards -Z. During stance counter the walk by the
    # same distance, pivoting over the heel and ball as each contacts.
    if k <= 8:
        z = (k - 4) * stride / 16.0 + sole[pivot, 2] - q[pivot, 2] + 7.0
    else:
        z = [281.0, 258.0, 185.0, 59.0, -94.0, -226.0, -282.0][k - 9]
    x = sign * (130.0 + (8.0 * np.sin(np.pi * (k - 8) / 8.0) if k > 8 else 0.0))
    # Sub-millimetre interpolation sag varies through heel and ball roll.
    clearance = (
        stance_clearance
        if stance_clearance is not None
        else [0.51, 0.61, 0.84, 0.85, 0.68, 0.97, 0.992, 0.966, 0.22]
    )
    clearance = [*clearance, *([0.4] * 7)]
    return np.array([x, height[k] + clearance[k] - q[pivot, 1], z]), roll


def contacts(sole):
    # Project the outsole along all pitch angles between heel strike and
    # toe-off. A slight roll samples the outside edge of the welt, too.
    x, y, z = sole.T[:, :, None]
    tilt = np.linspace(-0.18, 0.54, 721)
    support = np.unique(
        [(x * roll + y + z * tilt).argmin(0) for roll in (-0.025, -0.007, 0.0, 0.007, 0.025)]
    )
    return (sole[support] * 0.001).round(6).tolist()


def fit(a, shoe_index=6, height=926.0, scale=1.12, stance_clearance=None):
    g = a.g
    rig = Rig(g)
    rest = np.linalg.inv(rig.ibm)[:, :3, 3].astype(float) * 1000.0
    idle = next(q for q in a.doc["animations"] if q["name"] == "idle_loop")
    for c in idle["channels"]:
        if c["target"] == {"node": 1, "path": "translation"}:
            output = idle["samplers"][c["sampler"]]["output"]
            keys = g.accessor(output).copy()
            keys[:, 1] = keys[0, 1] + 0.0001
            a.stream(output, keys)
    anim = next(q for q in a.doc["animations"] if q["name"] == "walk_loop")
    keys = {}
    for c in anim["channels"]:
        k = c["target"]
        keys[k["node"] - 1, k["path"]] = anim["samplers"][c["sampler"]]["output"]
    time = g.accessor(anim["samplers"][0]["input"]).ravel().astype(float)
    assert len(time) == 17
    raw = g.accessor(keys[0, "translation"]).astype(float) * 1000.0
    phase = np.arange(17) * np.pi / 8.0
    raw[:, 0] = -14.0 * np.cos(phase)
    raw[:, 1] = height + 17.0 * np.cos(2.0 * phase)
    raw[-1] = raw[0]
    a.stream(keys[0, "translation"], raw * 0.001)
    hip = Rotation.from_quat(g.accessor(keys[0, "rotation"]))
    shoes = a.parts[shoe_index]["POSITION"].astype(float) * 1000.0
    stride = time[-1] * 1250.0 / scale
    for sign, j, start in [(1, 10, 4), (-1, 19, 12)]:
        thigh = rest[j + 1] - rest[j]
        calf = rest[j + 2] - rest[j + 1]
        A = np.linalg.norm(thigh)
        B = np.linalg.norm(calf)
        sole = shoes[shoes[:, 0] * sign > 0] - rest[j + 2]
        if sign == 1:
            a.doc["nodes"][0]["extras"]["sole_contacts"] = contacts(sole)
        streams = []
        for i in range(16):
            k = (i - start) % 16
            target, foot = ankle(sole, sign, k, stride, stance_clearance)
            origin = raw[i] + hip[i].apply(rest[j] - rest[0])
            across = target - origin
            d = np.linalg.norm(across)
            if d > A + B - 0.75:
                raise ValueError(("reach", sign, k, d - A - B))
            mid = (d * d + A * A - B * B) / (2.0 * d)
            aim = unit(across)
            forward = np.array([0.078 * sign, 0.0, -1.0])
            out = unit(forward - aim * np.dot(aim, forward))
            knee = origin + mid * aim + out * np.sqrt(A * A - mid * mid)
            qa = align(thigh, knee - origin)
            qb = align(calf, target - knee)
            streams.append(
                [
                    q.as_quat()
                    for q in (
                        hip[i].inv() * qa,
                        qa.inv() * qb,
                        qb.inv() * foot,
                        Rotation.identity(),
                    )
                ]
            )
        for off, data in enumerate(np.array(streams + [streams[0]]).transpose(1, 0, 2)):
            a.stream(keys[j + off, "rotation"], data)


def settle(a, lateral=0.31, pitch=0.62, elbow=4.8):
    # Relax the outstretched idle stance, leaving the long search stride
    # its own abduction to clear the lower pockets as both arms swing.
    idle = next(clip for clip in a.doc["animations"] if clip["name"] == "idle_loop")
    for c in idle["channels"]:
        joint = c["target"]["node"]
        if joint not in (7, 8, 16, 17):
            continue
        out = idle["samplers"][c["sampler"]]["output"]
        track = Rotation.from_quat(a.g.accessor(out)).as_euler("XYZ", degrees=True)
        if joint in (7, 16):
            track[:, 0] = pitch
            track[:, 2] = lateral * (1 if joint == 7 else -1)
        else:
            track[:, 0] = elbow
        a.stream(out, Rotation.from_euler("XYZ", track, degrees=True).as_quat())
