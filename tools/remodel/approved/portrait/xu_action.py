"""R04. Keep the feet planted and both hands above the desk without adding tracks or keys."""

import numpy as np
from finish_mesh import bell, ease
from portrait import qiao_motion
from scipy.spatial.transform import Rotation

from .xu_mesh import pieces
from .xu_tailor import put


def bind(p, r, b, w):
    if np.max(np.count_nonzero(w > 0, axis=1)) > 4:
        raise ValueError("four influences")
    ids = np.argsort(-w, axis=1, kind="stable")[:, :4]
    amt = np.take_along_axis(w, ids, axis=1)
    active = np.where(amt > 0.0, ids, 0)
    p["JOINTS_0"][r] = active[b]
    p["WEIGHTS_0"][r] = amt[b]


def footwear(a):
    for n, p, r, b, v, t, w in pieces(a):
        if not (n.startswith("legs") or n.startswith("oxford")):
            continue
        x, y, z = v.T
        j = 10 if n.endswith("R") else 19
        knee = np.clip(0.5 - (y - 457.0) / 330.0, 0.0, 1.0)
        knee += 0.32 * (ease(knee) - knee)
        ankle = 0.78 * ease((251.0 - y) / 107.0)
        toe = np.zeros(len(v))
        if n.startswith("oxford"):
            ahead = ease((-71.0 - z) / 52.0)
            ankle += ahead * (1.0 - ankle)
            toe = ease((-104.0 - z) / 55.0)
        w[:] = 0.0
        w[:, j] = 1.0 - knee
        w[:, j + 1] = knee * (1.0 - ankle)
        w[:, j + 2] = knee * ankle * (1.0 - toe)
        w[:, j + 3] = knee * ankle * toe
        bind(p, r, b, w)


def gait(a):
    for clip in a.doc["animations"]:
        pivot = clip["name"] in ("turn_left_loop", "turn_right_loop")
        if not pivot and clip["name"] not in ("left_loop", "right_loop"):
            continue
        for ch in clip["channels"]:
            k = ch["target"]
            name = a.doc["nodes"][k["node"]]["name"]
            if k["path"] != "rotation" or name not in ("ThighL", "ThighR"):
                continue
            j = clip["samplers"][ch["sampler"]]["output"]
            orig = a.g.accessor(j)
            ang = Rotation.from_quat(orig).as_euler("xyz", degrees=True)
            s = 1.0 if name == "ThighL" else -1.0
            if pivot:
                ang[:, 2] += s * 1.25
            else:
                ang[:, 2] = s * 4.35 + ang[:, 2] * (3.52 / 23.0)
            out = Rotation.from_euler("xyz", ang, degrees=True).as_quat()
            out[(out * orig).sum(1) < 0] *= -1.0
            a.stream(j, out)


def cut(a):
    for n, p, r, b, v, t, w in pieces(a):
        if not (n.startswith("hand") or n.startswith("sleeve")):
            continue
        s = 1.0 if n.endswith("R") else -1.0
        j = 6 if s > 0.0 else 15
        x, y, z = v.T
        cuff = ease((1010.0 - y) / 121.0)
        center = 193.55 - 0.096 * (y - 880.0)
        mid = -40.9 + 0.263 * (y - 878.0)
        q = v.copy()
        shift = 7.4 * ease((1152.0 - y) / 222.0) + 4.4 * ease((892.0 - y) / 76.0)
        if n.startswith("hand"):
            # Keep a soft wrist taper inside the turnback of the cuff.
            heel = ease((y - 837.0) / 34.0)
            left = s * x
            a0 = 192.6 - 0.071 * (y - 876.0)
            z0 = -42.1 + 0.31 * (y - 875.0)
            q[:, 0] = s * (left + heel * (center + 0.713 * (left - a0) - left))
            q[:, 2] += heel * (mid + 0.72 * (z - z0) - z)
            # Thumb to palm bridge follows the hand; only the phalanges curl.
            q[:, 0] += s * shift
            finger = w[:, j + 3] * ease((825.0 - y) / 32.0) * ease((z + 81.0) / 7.0)
            w[:] = 0.0
            w[:, j + 3] = finger
            w[:, j + 2] = (1.0 - finger) * cuff
            w[:, j + 1] = 1.0 - w[:, j + 2] - w[:, j + 3]
            bind(p, r, b, w)
            put(p, r, b, v, t, q, mask=None)
        else:
            if s < 0.0:
                q[:, 0] -= 6.5 * ease((1135.0 - y) / 196.0)
            q[:, 0] += s * ease((1005.0 - y) / 112.0) * (np.abs(q[:, 0]) - center) * 0.041
            q[:, 2] += ease((1005.0 - y) / 112.0) * (z - mid) * 0.019
            q[:, 0] += s * shift
            forearm = ease((1200.0 - y) / 154.0)
            lower = y < 1070.0
            w[lower] = 0.0
            w[lower, j + 2] = cuff[lower]
            w[lower, j + 1] = forearm[lower] * (1.0 - cuff[lower])
            w[lower, j] = 1.0 - w[lower].sum(1)
            bind(p, r, b, w)
            put(p, r, b, v, t, q)


def swing(anim, angles, s):
    x, y, z = angles.T
    if anim == "back_loop":
        z += s * 2.61
    elif anim in ("left_loop", "right_loop"):
        z += s * 4.9
    elif anim in ("sit_down", "stand_up", "sit_loop", "ride_loop"):
        open = ease((25.0 - x) / 16.0)
        z += s * (3.9 + 7.5 * open)
        x += 7.4 * ease((x + 1.3) / 15.0) * open
        y -= s * 3.8
    elif anim in ("search_loop", "bandage_loop", "crouch_loop"):
        z += s * 6.6
        x += 12.0 * ease((54.0 - x) / 22.0)
        y -= s * 2.0
    elif anim in ("interact", "speak_loop", "torch_loop"):
        z += s * (5.1 + 4.0 * (s < 0.0)) * ease((54.0 - abs(x)) / 23.0)
    else:
        return False
    return True


def arms(a):
    qiao_motion.bend(a)
    for clip in a.doc["animations"]:
        name = clip["name"]
        for ch in clip["channels"]:
            k = ch["target"]
            bone = a.doc["nodes"][k["node"]]["name"]
            if k["path"] != "rotation" or bone not in ("ArmL", "ArmR"):
                continue
            j = clip["samplers"][ch["sampler"]]["output"]
            orig = a.g.accessor(j)
            ang = Rotation.from_quat(orig).as_euler("xyz", degrees=True)
            s = 1.0 if bone == "ArmL" else -1.0
            if not swing(name, ang, s):
                continue
            out = Rotation.from_euler("xyz", ang, degrees=True).as_quat()
            out[(out * orig).sum(1) < 0] *= -1.0
            a.stream(j, out)


def pending(a, index):
    """Use the retargeted key when several corrections share a stream."""
    raw = a.g.accessor(index)
    view = a.doc["accessors"][index]["bufferView"]
    if view not in a.changes:
        return raw
    if raw.dtype != np.float32:
        raise ValueError("R04 animation encoding")
    return np.frombuffer(a.changes[view], np.float32).reshape(raw.shape)


def _type_keys(bone, e):
    # Roll the palms over the keyboard. The two wrists alternate across 17 existing keys.
    s = 1.0 if bone.endswith("L") else -1.0
    if bone.startswith("Arm"):
        e[:] = [42.5, 11.6 * s, -1.75 * s]
    elif bone.startswith("Elbow"):
        phi = np.linspace(0.0, np.pi * 2.0, len(e))
        e[:, 0] = 46.94 + s * 0.54 * np.sin(phi) + 0.24 * np.sin(2.0 * phi)
    elif bone.startswith("Hand"):
        phi = np.linspace(0.0, np.pi * 2.0, len(e))
        e[:, 0] = 3.5 + s * 0.78 * np.cos(phi)
        e[:, 1] = s * (74.4 + 1.24 * np.cos(phi))
        e[:, 2] = s * (-4.0 - 3.1 * s * np.sin(phi) - 1.24 * np.sin(3.0 * phi))
    elif bone.startswith("Fingers"):
        e[:] = [3.8, 0.2 * s, -13.2 * s]
    else:
        return False
    return True


def adjust(a):
    """The 0.96-scale avatar sits between the classroom seat and desk.
    Calibrate the existing hip keys in millimetres against both shoe soles.
    Fold the rear pleats over the seat while the front clears the desk lip.
    """
    for clip in a.doc["animations"]:
        name = clip["name"]
        if name not in ("sit_loop", "sit_down", "stand_up", "type_loop"):
            continue
        typing = name == "type_loop"
        for ch in clip["channels"]:
            k = ch["target"]
            bone = a.doc["nodes"][k["node"]]["name"]
            sam = clip["samplers"][ch["sampler"]]
            idx = sam["output"]
            orig = pending(a, idx)
            v = orig.astype(float)
            h = (
                np.linspace(0.0, 1.0, len(v))
                if name == "sit_down"
                else np.linspace(1.0, 0.0, len(v))
                if name == "stand_up"
                else np.ones(len(v))
            )
            u = ease(h)
            enter = 1.0 - ease(h / 0.47)
            d = ease((h - 0.26) / 0.74)
            if k["path"] == "translation":
                if bone == "Hips":
                    lift = [
                        -21.465,
                        -21.503,
                        -21.463,
                        -20.556,
                        -17.779,
                        -12.291,
                        -4.064,
                        4.672,
                        10.607,
                        17.13,
                        24.819,
                        33.013,
                        40.974,
                        48.015,
                        53.564,
                        57.174,
                        58.463,
                    ]
                    v[:, 1] += 0.001 * (
                        np.interp(h * 16.0, np.arange(17), lift) + (40.36 if typing else 0.0)
                    )
                    v[:, 2] -= 0.056 * u + 0.123 * ease((0.58 - h) / 0.5) + 0.015 * bell(h, 0.32, 0.12)
                elif bone[:3] in ["Lap", "Rim", "Hem"]:
                    r = ("Lap", "Rim", "Hem").index(bone[:3])
                    j = int(bone[3:])
                    c = np.cos(np.pi * j / 6.0)
                    rise = np.array([2.0, 44.2, 50.2])[r]
                    v[:, 0] += 0.001 * np.sin(np.pi * j / 6.0) * np.array([9.0, 26.0, 18.0])[r] * enter
                    v[:, 2] -= (
                        0.001 * np.array([11.0, 53.0, 90.0])[r] * ease((c + 0.48) / 0.95) * enter
                    )
                    v[:, 1] += 0.001 * rise * ease((0.58 - c) / 0.6) * ease((u - 0.24) / 0.76)
                else:
                    continue
                a.stream(idx, v)
            elif k["path"] == "rotation":
                e = Rotation.from_quat(v).as_euler("xyz", degrees=True)
                x, y, z = e.T
                if bone.startswith("Thigh"):
                    x += -8.12 * d + 19.65 * enter
                elif bone.startswith("Knee"):
                    x += 8.12 * d - 19.65 * enter
                elif typing and _type_keys(bone, e):
                    pass
                elif bone in ("ElbowL", "ElbowR"):
                    x += (
                        2.89 * u
                        + 38.0 * bell(h, 0.57, 0.30) * np.sin(np.pi * h)
                        + 49.0 * (1.0 - ease((h - 0.17) / 0.36))
                    )
                elif bone in ("ArmL", "ArmR"):
                    x += 1.3 * u - 24.0 * (1.0 - ease((h - 0.10) / 0.42))
                else:
                    continue
                out = Rotation.from_euler("xyz", e, degrees=True).as_quat()
                out[(out * orig).sum(1) < 0] *= -1.0
                a.stream(idx, out)
