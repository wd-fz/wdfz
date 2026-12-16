"""Sit the same panels on the classroom chair. All dimensions in mm."""

import numpy as np
from meshutil import vertex_normals, weld
from pupils.shape import bell, ease
from wraith import chart

from . import slouch

SHIFT = np.array([0.0, -367.3, -116.5])
SOLE = 0.24


def torso(v):
    x, y, z = v.T
    # The back falls over the hips. At the front the rib gathers above
    # the horizontal thighs, bringing the bottom of the zip up with it.
    lift = ease((1252.0 - y) / 421.0)
    apron = ease((56.0 - z) / 144.0)
    bottom = ease((1153.0 - y) / 303.0)
    lower = bell(y, 1001.0, 93.0)
    side = np.tanh(x / 31.0)
    fold = np.sin(0.051 * y + 0.023 * z + side) * lower
    dy = bottom * (-19.7 + 122.0 * apron)
    dx = side * (abs(x) / 162.0) ** 2 * (6.2 * bottom + 3.96 * fold)
    dz = lift * 91.4 + np.tanh(z / 41.0) * 4.37 * fold
    dz += 5.82 * ease((y - 1283.0) / 48.0) * ease((z - 16.0) / 39.0)
    return v + SHIFT + np.c_[dx, dy, dz]


def feet(x):
    return np.where(x > 0.0, -415.2, -394.8)


def shoe(v):
    x, _y, _z = v.T
    return v + np.c_[np.sign(x) * 4.71, np.full(len(v), SOLE), feet(x)]


def hip(q):
    # Leave the inner seams coincident through the whole rise. The last
    # continuous ring winds from the cushion to the front of the lap.
    front = np.array(
        [
            [655.0, -132.0],
            [639.0, -129.0],
            [628.0, -125.0],
            [616.0, -124.0],
            [606.0, -126.0],
            [598.0, -134.0],
        ]
    )
    back = np.array(
        [[657.0, 30.0], [611.0, 48.0], [567.0, 60.0], [514.0, 56.0], [470.0, 28.0], [446.0, -21.0]]
    )
    out = q[:6].copy()
    for n, r in enumerate(out):
        x, y, z = q[n].T
        u = (z - z[10]) / (z[2] - z[10])
        yz = front[n] + u[:, None] * (back[n] - front[n])
        if n == 5:
            yz[:, 1] -= 13.1 * ease((800.0 - y) / 22.0)
        else:
            yz[:, 1] -= np.sin(u * np.pi) * [1.1, 2.0, 4.8, 12.0, 19.0][n]
        r[:, 0] = x * (0.88 + 0.097 * n / 5.0)
        r[:, 1:] = yz
    return out


def trouser(v, side):
    # Separate the long outside bend over the kneecap from the short
    # compressed folds behind it, then return to the original cuff.
    q = v.reshape(-1, 25, 3)
    out = q.copy()
    out[:6] = hip(q)
    front = np.array(
        [
            [598.0, -147.0],
            [600.0, -164.0],
            [602.0, -187.0],
            [604.0, -221.0],
            [605.0, -266.0],
            [603.0, -316.0],
            [597.0, -369.0],
            [578.0, -412.0],
            [551.0, -448.0],
            [518.0, -469.0],
            [477.0, -480.0],
            [433.0, -477.0],
            [390.0, -469.0],
            [355.0, -461.0],
            [323.0, -451.0],
            [290.0, -438.0],
        ]
    )
    back = np.array(
        [
            [445.7, -45.0],
            [445.7, -71.0],
            [445.8, -107.0],
            [446.0, -151.0],
            [446.0, -192.0],
            [446.3, -227.0],
            [445.0, -256.0],
            [440.0, -278.0],
            [432.0, -293.0],
            [422.0, -302.0],
            [409.0, -308.0],
            [395.0, -310.0],
            [378.0, -312.0],
            [357.0, -313.0],
            [331.0, -309.0],
            [300.0, -298.0],
        ]
    )
    foot = feet(side)
    for n in range(6, len(q)):
        x, _y, z = q[n].T
        child = out[n]
        child[:, 0] += side * 4.71 * ease((n - 6.0) / 7.0)
        if n < 22:
            u = (z - z[12]) / (z[0] - z[12])
            bend = ease((n - 12.0) / 10.0)
            yz = front[n - 6] + u[:, None] * (back[n - 6] - front[n - 6])
            yz[:, 1] += bend * (foot + 343.0)
            # Short compression folds on the inside of the knee.
            a = np.arange(25) * np.pi / 12.0
            bunch = bell(n, 16.4, 2.62) * ease((u - 0.51) / 0.44)
            skirt = bell(n, 10.0, 3.2) * 0.039 * abs(x - 81.0 * side)
            yz[:, 0] += np.minimum(2.7, skirt) * ease((u - 0.46) / 0.51)
            yz[:, 1] += bunch * (4.56 * np.cos(2.73 * n + 0.89 * side + np.sin(a) * 2.3))
            child[:, 1:] = yz
        else:
            child[:, 2] += foot
            child[:, 1] += SOLE
        child[-1] = child[0]
    d = out[:13, :, 1] - 445.4
    out[:13, :, 1] = 445.4 + 0.5 * (d + np.hypot(d, 1.46))
    return out.reshape(-1, 3)


def wrist(side):
    # Frame in the right-hand half, reflected at the end for the left.
    return np.array([139.0 + 2.0 * side, 802.3 - 3.8 * side, -351.3 - 3.3 * side])


def sleeve(v, side, weights):
    from pupils.row_pose import aim

    scale = np.array([side, 1.0, 1.0])
    a = np.array([158.0, 1317.0, 4.3])
    b = np.array([199.0, 1079.0, -2.0])
    c = np.array([201.0, 870.0, -26.0])
    h = a + SHIFT
    e = np.array([221.0, 767.0 - side * 2.1, -175.2])
    wrist_pos = wrist(side)
    pos = v * scale
    upper = aim(b - a, e - h)
    shoulder = (pos - a) @ upper.T + h
    shoulder += (e - ((b - a) @ upper.T + h)) * ease((1295.0 - pos[:, 1]) / 214.0)[:, None]
    # The sleeve tapes roll over the outside of the elbow and arrive
    # on top of the wrist. Rotate the cloth only after the elbow bend.
    d = np.array([0.0, 1.0, 0.0])
    axis = (e - wrist_pos) / np.linalg.norm(wrist_pos - e)
    right = np.cross(d, axis)
    right /= np.linalg.norm(right)
    up = np.cross(axis, right)
    lower = np.stack([up, axis, right], axis=1) @ aim(c - b, [0.0, -1.0, 0.0])
    fore = (pos - c) @ lower.T + wrist_pos
    fore += (e - ((b - c) @ lower.T + wrist_pos)) * ease((pos[:, 1] - 888.0) / 191.0)[:, None]
    r = ease((1173.0 - pos[:, 1]) / 204.0)
    posed = shoulder + (fore - shoulder) * r[:, None]
    lift = weights[:, 1:3].sum(1)
    lift[:37] = 0.0
    base = torso(v) * scale
    out = base + (posed - base) * lift[:, None]
    turn(out, side)
    return out * scale


def turn(v, side):
    # Spread the armpit side of the elbow over the whole bend.
    q = v[:1110].reshape(30, 37, 3)
    k = np.arange(len(q))[:, None]
    a = np.arange(37)[None, :]
    from scipy.ndimage import gaussian_filter

    dist = np.minimum(abs(a - 31.4), 36.0 - abs(a - 31.4))
    inside = ease((12.9 - dist) / 5.0) * ease((k - 11.0) / 2.0) * ease((21.0 - k) / 2.0)
    u = (k - 12.0) / 8.0
    path = q[12] + u[:, :, None] * (q[20] - q[12])
    path[:, :, 2] += 10.75 * np.sin(u * np.pi)
    path[:, :, 1] += 1.36 * np.sin(u * np.pi)
    q += (path - q) * 0.68 * inside[:, :, None]
    smooth = gaussian_filter(q[:, :36], (1.5, 1.5, 0.0), mode=["nearest", "wrap", "nearest"])
    q[:, :36] += (smooth - q[:, :36]) * inside[:, :36, None]
    # Room for the carpal bones under the turned ribbing.
    rim = ease((k - 21.0) / 5.0)
    center = q[:, :36].mean(1)[:, None, :]
    q += (q - center) * (0.117 * rim[:, :, None])
    q[:, :, 1] += rim * (2.7 - 1.1 * side)
    q += ease((k - 19.0) / 7.0)[:, :, None] * [-8.32 + 1.13 * side, 1.11, -21.02]
    # Flatten only the cloth resting on the desk, including the pen
    # lying under the left cuff. Leave the rolled lip above the hand.
    height = q[:, :, 1]
    floor = 762.4 if side > 0 else 770.5
    touch = ease((-q[:, :, 2] - 209.0) / 46.0) * ease((k - 16.0) / 4.0)
    gap = height - floor
    height += touch * (np.hypot(gap, 4.4) - gap) * 0.5
    q[:, -1] = q[:, 0]


def hand(v, side):
    x, y, z = (v * [side, 1.0, 1.0]).T
    u = ease((867.0 - y) / 63.0)
    angle = 0.558 - 0.16 * u
    up = x - 201.0 + 3.2 * u - 1.94 * (1.0 - u)
    across = z + 26.0 + 10.61 * u
    length = (y - 870.0) * (1.0 - 0.068 * u)
    dx = length * np.sin(angle) + across * np.cos(angle)
    dz = length * np.cos(angle) - across * np.sin(angle)
    points = (np.c_[dx, up, dz] + wrist(side)) * [side, 1.0, 1.0]
    if side < 0:
        points[:, 1] -= ease((868.0 - y) / 72.0) * 6.21
    # The fingers touch down in a shallow fan, the little finger a
    # few millimetres higher. Keep a free bend at the last knuckles.
    outward = ease((z + 29.0) / 17.0)
    pressure = 4.11 + 1.89 * outward if side > 0 else 3.16 + 1.44 * outward
    points[:, 1] -= ease((779.0 - y) / 37.0) * pressure
    return points


def hands(p):
    v = p["POSITION"].astype(float) * 1000.0
    for side in [1, -1]:
        mask = v[:, 0] * side > 0.0
        v[mask] = hand(v[mask], side)
    v = slouch.forward(v)
    f = p["indices"].astype(int)
    q, t, b = weld(v, f, tol=0.0002)
    chart.install(p, v, f, p["TEXCOORD_0"].astype(float), vertex_normals(q, t)[b])


def place(a, b, items, selection):
    from wraith import stitch

    panels = []
    for k, (v, t, uv, j, w) in enumerate(items):
        if k in (7, 8):
            q = trouser(v, 1 if k == 7 else -1)
        elif k in (1, 2):
            q = sleeve(v, 1 if k == 1 else -1, w)
        else:
            q = torso(v)
        q = slouch.forward(q)
        if k in (1, 2):
            slouch.gather(q, 1.0 if k == 1 else -1.0)
        panels.append((q, t, uv, j, w))
    keep = stitch.join(b.parts[1], panels)
    if not np.array_equal(keep, selection):
        raise ValueError("different sitting seam")
    for k in (2, 3):
        for name in ("POSITION", "TEXCOORD_0", "indices", "NORMAL", "TANGENT"):
            b.parts[k][name] = a.parts[k][name].copy()
    b.parts[2]["POSITION"] = (shoe(b.parts[2]["POSITION"].astype(float) * 1e3) * 0.001).astype("f")
    hands(b.parts[3])
    for p in b.parts[:4]:
        for key in ("JOINTS_0", "WEIGHTS_0"):
            p.pop(key, None)
    head = next(n for n in b.doc["nodes"] if n["name"] == "Visage")
    head["translation"] = (np.array(a.doc["nodes"][25]["translation"]) + SHIFT * 0.001).tolist()
