"""Preserve clip timing and cadence while clearing the sleeves and thighs."""

import numpy as np
from scipy.spatial.transform import Rotation

from finish_mesh import ease, unit


def sidestep(actor):
    changed = []
    for clip in actor.doc["animations"]:
        pivot = clip["name"] in ("turn_left_loop", "turn_right_loop")
        if not pivot and clip["name"] not in ("left_loop", "right_loop"):
            continue
        for ch in clip["channels"]:
            target = ch["target"]
            thigh = actor.doc["nodes"][target["node"]]["name"]
            if target["path"] != "rotation" or thigh not in ("ThighL", "ThighR"):
                continue
            index = clip["samplers"][ch["sampler"]]["output"]
            keys = actor.g.accessor(index)
            angles = Rotation.from_quat(keys).as_euler("xyz", degrees=True)
            # Preserve the phase of lateral push and recovery. The old
            # opposed +/-23 degrees took each knee past the other one.
            s = 1.0 if thigh == "ThighL" else -1.0
            if pivot:
                # Keep the knees separated when a run blends into a pivot.
                angles[:, 2] += 1.4 * s
            elif not (22.9 < np.ptp(angles[:, 2]) * 0.5 < 23.1):
                raise ValueError("Unexpected lateral gait")
            else:
                angles[:, 2] = s * 8.7 + (8.1 / 23.0) * angles[:, 2]
            new = Rotation.from_euler("xyz", angles, degrees=True).as_quat()
            new[(new * keys).sum(1) < 0] *= -1
            actor.stream(index, new)
            changed.append(index)
    if len(set(changed)) != 8:
        raise ValueError("incomplete gait")


def pose_arm(anim, e, side):
    # Work in local space. The same tracks also drive partially blended
    # upper-body actions, e.g. reaching while seated or sidestepping.
    x, y, z = e.T
    left = side > 0
    if anim == "back_loop":
        z += side * (2.5 if left else 4.07)
    elif anim in ("vault", "collapse"):
        if not left:
            z -= 1.53 * ease((12.0 - abs(x)) / 10.0)
        if anim == "collapse":
            z += side * 4.4 * ease((26.0 - abs(z)) / 24.0)
    elif anim == "turn_right_loop" and not left:
        z -= 1.9
    elif anim == "left_loop" and not left:
        z -= 6.92
    elif anim == "right_loop" and left:
        z += 6.61
    elif anim in ("sit_down", "stand_up", "sit_loop"):
        if anim != "sit_loop":
            free = ease((21.0 - x) / 4.0)
            z += side * (7.2 if left else 8.7) * free
            x += 11.2 * ease(x / 8.0) * free
        # Match the seated end of the two transitions to the held pose.
        f = ease((side * y - 0.1) / 8.9)
        z += side * f * 8.6
        y -= side * f * 4.6
    elif anim in ("bandage_loop", "search_loop", "crouch_loop"):
        z += side * (7.4 if left else 6.0)
        x += (16.8 if anim == "bandage_loop" else 14.1) * ease((55.5 - x) / 26.0)
        if anim == "crouch_loop":
            z += side * 9.8
            y -= side * 3.4
    elif anim in ("interact", "speak_loop", "torch_loop"):
        if anim == "interact" and not left:
            # The hand travels outside the knee before the final reach.
            z -= 6.5 * ease((30.0 - abs(x)) / 21.0)
            z -= 10.8 * ease((x - 7.0) / 20.0) * ease((59.0 - x) / 16.0)
        z += side * (7.8 if anim == "torch_loop" else 11.3) * ease((45.0 - abs(x)) / 27.0)
        if not left:
            z -= 2.0 * ease((abs(x) - 27.0) / 12.0)
    else:
        return False
    return True


def arms(a):
    for c in a.doc["animations"]:
        anim = c["name"]
        for ch in c["channels"]:
            name = a.doc["nodes"][ch["target"]["node"]]["name"]
            if name not in ["ArmL", "ArmR"] or ch["target"]["path"] != "rotation":
                continue
            idx = c["samplers"][ch["sampler"]]["output"]
            V = a.g.accessor(idx)
            e = Rotation.from_quat(V).as_euler("xyz", degrees=True)
            if not pose_arm(anim, e, 1 if name == "ArmL" else -1):
                continue
            q = Rotation.from_euler("xyz", e, degrees=True).as_quat()
            q[np.sum(q * V, axis=1) < 0] *= -1
            a.stream(idx, q)


# The finger rotations were about global X, independent of the plane
# of the palm. Keep the open hand through the seated transitions.
def bend(a, factor=0.745):
    for clip in a.doc["animations"]:
        for ch in clip["channels"]:
            name = a.doc["nodes"][ch["target"]["node"]]["name"]
            if name not in ["FingersL", "FingersR"] or ch["target"]["path"] != "rotation":
                continue
            index = clip["samplers"][ch["sampler"]]["output"]
            v = a.g.accessor(index)
            e = Rotation.from_quat(v).as_rotvec()
            normal = unit(
                np.array([0.34, 0.0, -0.94]) if name == "FingersL" else np.array([0.51, 0.0, 0.86])
            )
            if clip["name"] in ("sit_down", "stand_up"):
                e[:, 0] = np.deg2rad(9.0)
            corrected = Rotation.from_rotvec(e[:, :1] * normal * factor).as_quat()
            corrected[(corrected * v).sum(1) < 0] *= -1
            a.stream(index, corrected)


# The old 68 degree upward rotation in the swing phase drove the toe
# into the same calf. Ease into the limit without changing the cadence.
def ankle(a, lim=14.0):
    for clip in a.doc["animations"]:
        if clip["name"] != "run_loop":
            continue
        for ch in clip["channels"]:
            if ch["target"]["path"] != "rotation":
                continue
            name = a.doc["nodes"][ch["target"]["node"]]["name"]
            if name not in ("FootL", "FootR"):
                continue
            j = clip["samplers"][ch["sampler"]]["output"]
            keys = a.g.accessor(j)
            e = Rotation.from_quat(keys).as_euler("xyz", degrees=True)
            x = e[:, 0]
            x[:] = np.where(x > 24.0, 24.0 + lim * np.tanh((x - 24.0) / lim), x)
            q = Rotation.from_euler("xyz", e, degrees=True).as_quat()
            q[(q * keys).sum(1) < 0] *= -1
            a.stream(j, q)


def retarget(actor):
    sidestep(actor)
    arms(actor)
    bend(actor)
    ankle(actor)
