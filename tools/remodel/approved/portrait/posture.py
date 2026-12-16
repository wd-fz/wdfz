"""R01–03. Keep the hands, clothing and accessories clear during movement."""

from math import pi, sin

import numpy as np
from finish_mesh import ease
from scipy.spatial.transform import Rotation

from . import cuffs, grasp, seat, shoelast, waist
from . import qiao_motion as blends
from .kinematics import Motion, eul, rot
from .stride import LATERAL, adjust, squat, step
from .xu_action import pending


def uniform_arms(a):
    for clip in a.doc["animations"]:
        tag = clip["name"]
        if tag in ["sit_loop", "type_loop", "sit_down", "stand_up"]:
            continue
        for ch in clip["channels"]:
            tgt = ch["target"]
            bone = a.doc["nodes"][tgt["node"]]["name"]
            if tgt["path"] != "rotation" or bone not in ["ArmL", "ArmR", "ElbowL"]:
                continue
            side = 1 if bone[-1] == "L" else -1
            idx = clip["samplers"][ch["sampler"]]["output"]
            keys = a.g.accessor(idx)
            angles = Rotation.from_quat(keys).as_euler("xyz", degrees=True)
            x, y, z = angles.T
            if bone == "ElbowL":
                if tag not in ("search_loop", "bandage_loop", "crouch_loop"):
                    continue
                low = 51.0 if tag == "bandage_loop" else 47.0
                x += 21.0 * ease((low - x) / 26.0)
                q = Rotation.from_euler("xyz", angles, degrees=True).as_quat()
                q[(q * keys).sum(1) < 0] *= -1
                a.stream(idx, q)
                continue
            blends.pose_arm(tag, angles, side)
            if tag in (
                "idle_loop",
                "walk_loop",
                "run_loop",
                "limp_loop",
                "turn_left_loop",
                "turn_right_loop",
                "torch_loop",
                "back_loop",
                "left_loop",
                "right_loop",
                "interact",
                "vault",
                "collapse",
                "search_loop",
                "crouch_loop",
                "bandage_loop",
                "speak_loop",
            ):
                if tag == "right_loop" and side > 0:
                    z += 2.65
                lower = 7.9
                if tag in ("search_loop", "crouch_loop", "bandage_loop"):
                    lower = 1.8
                z[:] = side * np.maximum(
                    z * side, lower * ease((32.0 - abs(x)) / 17.0) if lower > 4.0 else lower
                )
            elif tag == "ride_loop":
                z[:] = 10.0 * side
                x += 13.0
            else:
                continue
            q = Rotation.from_euler("xyz", angles, degrees=True).as_quat()
            q[(q * keys).sum(1) < 0] *= -1
            a.stream(idx, q)


def widen(a):
    for clip in a.doc["animations"]:
        tag = clip["name"]
        if tag not in [
            "crouch_loop",
            "left_loop",
            "back_loop",
            "run_loop",
            "right_loop",
            "walk_loop",
        ]:
            continue
        for ch in clip["channels"]:
            b = ch["target"]
            name = a.doc["nodes"][b["node"]]["name"]
            if name not in ["ArmL", "ArmR"] or b["path"] != "rotation":
                continue
            sign = 1 if name == "ArmL" else -1
            idx = clip["samplers"][ch["sampler"]]["output"]
            v = pending(a, idx)
            l = Rotation.from_quat(v).as_euler("xyz", degrees=True)
            z = {
                "crouch_loop": 9.5,
                "left_loop": 4.2 if sign < 0 else 1.0,
                "back_loop": 3.8,
                "run_loop": 2.5,
                "right_loop": 2.0 if sign > 0 else 0.0,
                "walk_loop": 1.2,
            }[tag]
            # At the first running step the near knee rises before the
            # cuff clears it. Leave room even in slow crouch crossfades.
            if a.role == "lin" and sign > 0:
                z += {"crouch_loop": 4.6, "run_loop": 3.4}.get(tag, 0.0)
            l[:, 2] += z * sign
            q = Rotation.from_euler("xyz", l, degrees=True).as_quat()
            q[(q * v).sum(1) < 0] *= -1
            a.stream(idx, q)


BANDAGE = {
    "class_girl": [18.90, 11.38, -10.73, -19.65, 14.20, 25.26, 12.31, 28.71, -1.41, 15.55],
    "class_boy": [20.2, 11.63, -13.21, -21.27, 15.78, 21.46, 13.96, 41.94, -8.58, 33.18],
    "lin": [19.73, 13.65, -16.06, 0.40, 10.45, 18.65, 12.05, 40.5, -6.73, 34.96],
    "shen": [7.4, 21.54, 2.56, -15.36, 14.83, 20.01, 8.03, 1.7, 5.26, 15.77],
    "qiao": [20.41, 8.97, -18.0, 1.99, 12.12, 23.9, 9.62, 45.0, -9.69, 35.0],
}


def band(a, l):
    base = a.local("sit_loop", 0.5)
    A = BANDAGE[a.model]
    for j, k, s in [(0, 6, 1.0), (1, 15, -1.0)]:
        rise, sweep, flex, roll = A[j * 4 : j * 4 + 4]
        for i, b in enumerate(l):
            wave = 2.0 * np.pi * i / 16.0
            q = sweep + (0.0 if j == 0 else 2.4 * np.sin(wave))
            lift = rise + (
                0.0
                if j == 0
                else (
                    0.75 if a.model == "qiao" else 0.38 if a.model in ("lin", "class_boy") else 0.0
                )
                + 0.9 * (1.0 - np.cos(wave))
            )
            b[k, :3, :3] = rot([9.0, 0.0, 0.0]) @ rot([lift, q * s, 0.0]) @ base[k, :3, :3]
            b[k + 1, :3, :3] = base[k + 1, :3, :3] @ rot([flex, 0.0, 0.0])
            b[k + 2, :3, :3] = base[k + 2, :3, :3] @ rot([A[j + 8], roll * s, 0.0])
            b[k + 3, :3, :3] = base[k + 3, :3, :3]


def drive(a, ls):
    if a.model != "qiao":
        return
    for t in ls:
        for j, s in [(6, 1.0), (15, -1.0)]:
            t[j, :3, :3] = rot([33.0, 7.0 * s, 8.0 * s])
            t[j + 1, :3, :3] = rot([53.0, 0.0, -6.0 * s])


def change(a):
    for c in a.a.doc["animations"]:
        tag = c["name"]
        if tag not in LATERAL and tag not in [
            "walk_loop",
            "run_loop",
            "crouch_loop",
            "search_loop",
            "bandage_loop",
            "drive_loop",
            "ride_loop",
        ]:
            continue
        l = a.samples(tag)
        bones = [0, 10, 11, 12, 13, 19, 20, 21, 22]
        if tag in LATERAL:
            adjust(a, tag, l)
            if a.model == "qiao" and tag.startswith("turn_"):
                for j, s in [(6, 1.0), (15, -1.0)]:
                    l[:, j, :3, :3] = rot([0.0, 0.0, 1.65 * s]) @ l[:, j, :3, :3]
                bones += [6, 15]
        elif tag in ["walk_loop", "run_loop"]:
            step(a, tag, l)
        else:
            squat(a, l, tag in ["drive_loop", "ride_loop"])
            if tag == "bandage_loop":
                band(a, l)
                bones += [6, 7, 8, 9, 15, 16, 17, 18]
            elif tag == "ride_loop" and a.model == "qiao":
                drive(a, l)
                bones += [6, 7, 15, 16]
            elif tag == "crouch_loop" and a.model == "qiao":
                for b in l:
                    b[15, :3, :3] = rot([0.0, 0.0, -12.5]) @ b[15, :3, :3]
                    b[6, :3, :3] = rot([0.0, 0.0, 8.75]) @ b[6, :3, :3]
                bones += [6, 15]
        a.write(c, l, bones)


# World pitch and roll, spine XYZ, head pitch, both arm arcs,
# trailing thigh and knee. The second coat settles on its satchel.
REST_POSE = {
    "class_boy": [
        88.7,
        3.56,
        2.8,
        -3.12,
        1.81,
        12.25,
        -14.9,
        52.1,
        -14.6,
        -38.12,
        19.5,
        -14.31,
        -40.9,
    ],
    "lin": [
        88.7,
        3.562,
        2.799,
        -3.125,
        1.807,
        12.251,
        -14.894,
        52.093,
        -14.576,
        -38.123,
        19.496,
        -14.305,
        -40.901,
    ],
    "shen": [
        86.725,
        -46.185,
        5.086,
        35.515,
        -12.986,
        12.494,
        -13.438,
        48.547,
        -35.897,
        -38.885,
        6.0,
        -5.0,
        -48.163,
    ],
    "qiao": [
        90.04,
        -3.609,
        -5.997,
        -1.305,
        2.576,
        8.0,
        -15.096,
        51.834,
        -24.034,
        -36.071,
        16.46,
        -13.807,
        -41.575,
    ],
}


def rest(x):
    tilt, side, sx, sy, sz, neck, ax, az, bx, bz, cx, cz, k = x
    return {
        0: eul(rot([tilt, 0, 0]) @ rot([0.0, side, 0.0])),
        1: [sx, sy, sz],
        4: [neck, -0.54 * side + 24.0, -3.0],
        6: [ax, 0, az],
        15: [bx, 0, bz],
        19: [cx, 0, cz],
        20: [k, 0, 0],
    }


def ground(a):
    h = rest(REST_POSE["class_boy" if a.model == "class_girl" else a.model])
    nodes = list(h)
    for c in a.a.doc["animations"]:
        tag = c["name"]
        if tag in ["interact", "read_loop", "speak_loop", "torch_loop", "idle_loop"]:
            seq = a.samples(tag)
            for v in seq:
                m = a.world(v)
                v[0, 1, 3] += 0.001 * (1.85 - a.low(m, soles=True))
            a.write(c, seq, [0], torso=True)
        if tag not in ("collapse", "down_loop"):
            continue
        seq = a.samples(tag)
        for i, v in enumerate(seq):
            f = i / 16 if tag == "collapse" else 1.0
            t = f * f * (3.0 - 2.0 * f)
            p = sin(pi * t)
            a0 = np.array(list(h.values())) * t
            a0[3, 2] += 7.9 * (1.0 - t)
            a0[4, 2] -= 7.9 * (1.0 - t)
            a0[3, 0] += 21.0 * p
            a0[4, 0] += 27.0 * p
            a0[1, 0] -= 12.0 * p
            a0[2, 0] -= 13.0 * p
            a0[5, 0] += 21 * p
            a0[6, 0] -= 40 * p
            if a.model == "shen":
                a0[0, 2] += 14 * p
                a0[1, 1] -= 7 * p
            v[nodes, :3, :3] = rot(a0)
            v[0, 1, 3] = 0.0
            m = a.world(v)
            y = a.low(m)
            v[0, 1, 3] = 0.001 * (2.0 - y + 4 * p)
            v[0, 2, 3] = 0.315 * t + 0.042 * p
        a.write(c, seq, nodes, torso=True)


def hands(actor, role):
    grasp.palms(actor, role)
    cuffs.hands(actor, role)
    if role == "qiao":
        cuffs.forearm(actor)


def fit(actor, role, *, sleeve=cuffs.sleeves):
    original = actor.by_name(waist.cutline(role))["POSITION"].copy()
    if role != "qiao":
        cuffs.jacket(actor, role, fit=sleeve)
        waist.denim(actor, role)
        shoelast.tailor(actor, role)
        waist.hem(actor, role)
        waist.smooth_seams(actor, role, original)
        blends.bend(actor, factor=0.64)
        blends.sidestep(actor)
        blends.ankle(actor)
        uniform_arms(actor)
        widen(actor)
    shoelast.last(actor, role)
    motion = Motion(actor, role)
    seat.track(motion, role)
    seat.tune(motion)
    change(motion)
    ground(motion)
