"""R02 canvas satchel and the sling running from hip to shoulder."""

import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d
from scipy.spatial.transform import Rotation

from finish_mesh import bell, ease, unit
from meshutil import vertex_normals, weld

REST = np.array([[-0.8660254038, 0.0, 0.5], [0.5, 0.0, 0.8660254038], [0.0, 1.0, 0.0]])
POSE = (-118.1, 900.5, 183.6, 34.1, -4.8, -7.3)


def axes(pose):
    x, y, z, theta, pitch, roll = pose
    s, c = np.sin(np.deg2rad(theta)), np.cos(np.deg2rad(theta))
    basis = np.array([[-c, 0, s], [s, 0, c], [0, 1, 0]])
    basis = Rotation.from_euler("xy", [roll, pitch], degrees=True).as_matrix().T @ basis
    return np.array([x, y, z]), basis


def canvas(actor, pose=POSE):
    part = actor.by_name("R02Bag")
    v = part["POSITION"].astype(float) * 1000.0
    v, t, b = weld(v, part["indices"], tol=0.001)
    q = (v - (v.min(0) + v.max(0)) / 2.0) @ REST.T
    a, x, y = q.T
    edge = ease((abs(y) - 70.0) / 34.0)
    center, basis = axes(pose)
    row = np.rint(y / 26.25 + 4.0).astype(int)
    front = ease((a - 3.0) / 22.0)
    corner = ease((abs(x) - 77.0) / 13.0)
    depth = np.array([17.0, 24.0, 26.0, 24.0, 22.0, 28.0, 28.5, 25.0, 16.0])[row]
    height = np.array([-99.8, -86.0, -39.0, 3.0, 30.0, 35.0, 47.0, 86.0, 100.0])[row]
    scale = np.array([0.884, 0.974, 0.981, 0.974, 0.968, 0.976, 0.984, 0.99, 0.957])[row]
    # Compressed side gussets and the projecting lower lip of the flap.
    flap = front * ease((height - 24.0) / 10.0) * ease((60.0 - height) / 15.0)
    data = np.c_[
        a * 0.92 * (1.0 - 0.23 * edge) + front * (depth - 23.0 * (1.0 - 0.23 * edge)),
        x * scale,
        height + 4.2 * corner * flap,
    ]
    part["WEIGHTS_0"][:] = [0.41, 0.0, 0.59, 0.0]
    bag = data @ basis + center
    from .canvas import finish, webbing
    from .garment import bake

    bake(actor, part, data[b], finish, base=(70, 62, 52))
    webbing(actor)
    part["POSITION"][:] = bag[b] / 1000
    part["NORMAL"][:] = vertex_normals(bag, t)[b]
    return np.array([[0.0, -71.5, 91.0], [0.0, 65.0, 91.0]]) @ basis + center


def path(knots, x):
    curve = np.array(knots)
    return PchipInterpolator(curve[:, 0], curve[:, 1:])(x)


def weave(p, anchors):
    rest = p["POSITION"].astype(float).reshape(2, 165, 3) * 1000
    line = rest.mean(0)
    width = rest[1] - rest[0]
    rows = np.arange(165)
    start, end = anchors
    line[:42] = path(
        [
            (0, *start),
            (4, -148, 1028, 97),
            (10, -149, 1058, 43),
            (15, -145, 1079, -4),
            (20, -139, 1091, -49),
            (25, -124, 1102, -90),
            (30, -111, 1113, -122),
            (35, -93, 1131, -139),
            (40, -73, 1158, -145),
            (44, *line[44]),
            (47, *line[47]),
        ],
        rows[:42],
    )
    width[:40] = path(
        [
            (0, -22, 17, 16),
            (5, -10, 25, 15),
            (14, 0, 31, 8),
            (20, -3, 29, 9),
            (30, -14, 24, 17),
            (37, -25, 17, 6),
            (40, *width[40]),
        ],
        rows[:40],
    )
    width[72:86] = path(
        [
            (70, *width[70]),
            (73, -28.0, 16.0, 1.0),
            (78, -26.0, 17.0, 3.0),
            (82, -26.0, 17.0, 5.0),
            (86, *width[86]),
            (88, *width[88]),
        ],
        rows[72:86],
    )
    line[105:] = path(
        [
            (102, *line[102]),
            (104, *line[104]),
            (110, 73.0, 1328.0, 99.2),
            (118, 49.0, 1272.0, 118.8),
            (129, 16.0, 1201.0, 149.0),
            (145, -24.0, 1099.0, 194.0),
            (156, -49.0, 1032.0, 226.0),
            (164, *end),
        ],
        rows[105:],
    )
    width[107:] = path(
        [
            (104, *width[104]),
            (107, *width[107]),
            (121, -29.0, 11.0, -2.0),
            (134, -30.0, 7.0, 1.0),
            (147, -31.0, 1.0, -4.0),
            (156, -31.0, -5.0, -9.0),
            (164, -27.0, -14.0, -15.0),
        ],
        rows[107:],
    )
    line[:, 2] -= 1.82 * bell(rows, 41.0, 6.2) + 0.83 * bell(rows, 77.0, 6.2)
    line[:45] = gaussian_filter1d(line, 1.6, axis=0, mode="nearest")[:45] * ease(
        rows[:45, None] / 5.0
    ) + line[:45] * (1.0 - ease(rows[:45, None] / 5.0))
    width[:53] = gaussian_filter1d(width, 2.0, axis=0, mode="nearest")[:53]
    width = unit(width) * 32.0
    d = unit(np.gradient(line, axis=0))
    width = unit(width - d * np.sum(width * d, axis=1, keepdims=True)) * 32
    layer = np.stack([line - 0.5 * width, line + 0.5 * width]).reshape(-1, 3)
    # The sleeve is carried upward in a vault. Lift the inboard rail
    # off its crown while the adjoining edge stays close to the jacket.
    shoulder = bell(rows, 79.0, 4.95)
    layer += np.r_[0.51 * shoulder, 1.87 * shoulder][:, None] * [0.34, 0.65, -0.68]
    p["POSITION"][:] = layer / 1000.0
    p["NORMAL"][:] = vertex_normals(layer, p["indices"])


def bind(part, joints):
    j = part["JOINTS_0"].reshape(2, 165, 4)
    weight = part["WEIGHTS_0"].reshape(2, 165, 4)
    influence = np.eye(joints)[j]
    dense = (weight[..., None] * influence).sum(2)
    present = influence.sum(2) > 0
    r = np.arange(165)
    dense[:, :, 16] = 0.0
    dense[:, :, 19] = 0.0
    for i in range(76, 81):
        dense[:, i] = dense[::-1, i]
    smooth = gaussian_filter1d(dense, 2.55, axis=1, mode="nearest")
    front = path(
        [
            (0, 0.41, 0.0),
            (3, 0.41, 0.035),
            (10, 0.36, 0.29),
            (16, 0.29, 0.53),
            (23, 0.15, 0.71),
            (31, 0.03, 0.68),
            (37, 0.015, 0.49),
            (46, 0.003, 0.206),
            (50, 0.0, 0.12),
        ],
        r[:46],
    )
    back = path(
        [
            (125, 0.0, 0.096),
            (132, 0.01, 0.27),
            (139, 0.04, 0.39),
            (145, 0.16, 0.39),
            (151, 0.27, 0.28),
            (157, 0.35, 0.134),
            (162, 0.402, 0.02),
            (164, 0.41, 0.0),
        ],
        r[132:],
    )
    for sl, curve in ((slice(0, 46), front), (slice(132, None), back)):
        smooth[:, sl, :] = 0.0
        smooth[:, sl, :2] = curve
    smooth *= present
    smooth[:, :, 2] = 0.0
    smooth[:, :, 2] = np.maximum(1.0 - smooth.sum(2), 0.0)
    smooth /= smooth.sum(2, keepdims=True)
    output = np.take_along_axis(smooth, j, axis=2)
    weight[:] = output


def sling(actor, pose=POSE):
    taper(actor)
    p = actor.by_name("R02Strap")
    endpoints = canvas(actor, pose)
    weave(p, endpoints)
    bind(p, len(actor.doc["skins"][0]["joints"]))


def taper(actor):
    p = actor.by_name("R02_casualsuit")
    v = p["POSITION"].astype(float) * 1000
    x, y, z = v.T
    j = p["JOINTS_0"]
    w = p["WEIGHTS_0"]
    arm = np.sum(w * np.isin(j, [15, 16, 17]), axis=1)
    sleeve = (
        ease((arm - 0.21) / 0.52)
        * ease((x + 281.0) / 109.0)
        * bell(y, 1099.0, 136)
        * ease((y - 915.0) / 87.0)
    )
    jacket = (
        ease((0.61 - arm) / 0.42)
        * ease((-x - 36.0) / 83)
        * bell(y, 1100.0, 120.0)
        * ease((y - 957.0) / 82.0)
    )
    out = v.copy()
    out[:, 0] += (21.8 + 4.6 * bell(z, -107.0, 52)) * jacket - (
        26.0 + 12.8 * bell(y, 1095.0, 83) * bell(z, 19.0, 51)
    ) * sleeve
    active = abs(out[:, 0] - x) > 1.0e-5
    u, t, b = weld(v, p["indices"], tol=0.001)
    dest = u.copy()
    dest[b] = out
    from .condition import constrain

    constrain(u, t, dest)
    p["POSITION"][active] = dest[b[active]] / 1000
    n = p["NORMAL"][active].astype(float)
    d = vertex_normals(dest, t) - vertex_normals(u, t)
    n = unit(n + d[b[active]])
    p["NORMAL"][active] = n
    tan = p["TANGENT"][active, :3]
    p["TANGENT"][active, :3] = unit(tan - n * (tan * n).sum(1, keepdims=True))
