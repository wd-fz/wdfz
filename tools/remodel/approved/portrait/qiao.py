"""R03 jaw and auricle landmarks, in millimetres."""

import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.sparse.csgraph import dijkstra

from finish_mesh import bell, ease
from meshutil import adjacency

from .landmarks import rim_distance


def target(v, t, p, paired):
    u = v.copy()
    x, y, z = v.T
    a = abs(x + 0.3)
    sign = np.sign(x + 0.3)
    # The nose bridge and midline of the lower lip are separate curves.
    # Fit through the silhouettes on both sides of the median plane.
    plane = ease((-z - 75.0) / 26.0) * ease((33.0 - a) / 22.0)
    line = PchipInterpolator(
        [
            1483,
            1491,
            1496,
            1502,
            1507,
            1512,
            1518,
            1523,
            1527,
            1531,
            1535,
            1540,
            1546,
            1551,
            1555,
            1559,
            1563,
            1569,
            1582,
            1594,
            1606,
        ],
        [
            -77.0,
            -86.0,
            -98.0,
            -105.0,
            -107.5,
            -107.9,
            -106.5,
            -108.4,
            -111.2,
            -110.9,
            -113.2,
            -114.0,
            -111.7,
            -112.6,
            -116.2,
            -121.8,
            -124.2,
            -121.6,
            -114.9,
            -109.0,
            -110.5,
        ],
    )
    diff = line(np.clip(y, 1483.0, 1606.0)) - z
    chin = ease((1528.0 - y) / 7.0) * ease((y - 1482.0) / 9.0)
    push = 0.5 * (diff + np.sqrt(diff * diff + 0.025))
    u[:, 2] += plane * (0.75 * push + 0.23 * diff * ease((-z - 103.0) / 5.0)) * ease((1604.0 - y) / 20.0)
    u[:, 2] -= 1.72 * bell(y, 1563.0, 5.9) * bell(a, 0.0, 8.9) * ease((-z - 110.0) / 9.0)
    u[:, 1] -= 1.43 * bell(y, 1559.0, 14.3) * plane
    u[:, 1] += 1.97 * bell(y, 1494.0, 11.0) * plane
    # Match the return from the chin to the earlobe. Do not move the eyes.
    shape = (
        ease((a - 26.0) / 30.0)
        * ease((-z + 17.0) / 42.0)
        * ease((y - 1483.0) / 31.0)
        * ease((1636.0 - y) / 37.0)
    )
    u[:, 0] -= shape * (sign * (3.1 + 2.1 * bell(y, 1544.0, 34.0)) + 1.2 * bell(y, 1537.0, 40.0))
    u[:, 0] -= 0.83 * sign * bell(a, 30.0, 24.0) * bell(y, 1521.0, 25.0) * ease((-z - 54.0) / 25.0)
    u[:, 0] -= 0.44 * ease((a - 16.0) / 25.0) * bell(y, 1541.0, 48.0)
    u[:, 2] += 0.85 * bell(a, 41.0, 16.0) * bell(y, 1542.0, 32.0) * ease((-z - 81.0) / 18.0)
    px, py, pz = p.T
    px = abs(px)
    base = (
        ease((px - 53.0) / 11.0)
        * ease((py - 1515.0) / 20.0)
        * ease((1613.0 - py) / 18.0)
        * ease((pz + 61.0) / 16.0)
        * ease((7.0 - pz) / 13.0)
        * paired
    )
    Y = py - 1565.5
    Z = pz + 22.0
    tx = 64.6 + 0.84 * (px - 66.0) + 0.043 * Y + 0.04 * Z
    ty = 1577.3 + 0.916 * Y + 0.04 * Z
    tz = -12.5 + 1.08 * Z - 0.08 * Y + 0.53 * sign
    tx -= 2.68 * bell(Y, -23.0, 7.5) * ease((px - 68.0) / 7.0)
    tx -= 1.88 * bell(Y, 22.0, 9.0) * bell(px, 82.0, 7.0)
    u += (np.c_[sign * tx, ty, tz] - u) * base[:, None]
    A = adjacency(t, len(v))
    mean = A.sum(1).A
    soften = base * ease((px - 64.0) / 12.0) * (0.12 + 0.78 * ease((abs(Y) - 9.0) / 13.0))
    for i in range(7):
        u += 0.43 * soften[:, None] * (A @ u / mean - u)
    # Remove the abrupt reversal under the lower lip.
    smooth = (chin * plane * ease((1527.0 - y) / 9.0) * 0.85 + 0.28 * shape * bell(y, 1531.0, 15.0))[
        :, None
    ]
    for i in range(7):
        u += 0.39 * smooth * (A @ u / mean - u)
    lips(u, t, p, paired)
    return u, base


def ear_mask(p, paired, v, t):
    x, y, z = p.T
    k = np.where((abs(x) > 71) & (y > 1538) & (y < 1598) & (z < -7) & (z > -42) & paired)[0]
    return ease((15.0 - rim_distance(v, t, k)) / 10.5)


# Ordered medial loops in the hash-pinned R03 skin. Outer cutaneous surface,
# vermilion, mucosa, then the inner wall of the chin and philtrum.
LOW = [3920, 3933, 3938, 3940, 3942, 3952, 3959, 3965, 3968, 3972, 3973, 3974, 3954, 3951, 3922]
UP = [3982, 3977, 3969, 3964, 3966, 3970, 3971, 3983, 3990, 4001]


def lips(u, t, p, m):
    r = abs(p[:, 0])
    cx = p[:, 2] - 0.0148 * r * r
    y = p[:, 1]
    A = adjacency(t, len(u))
    a, b = A.nonzero()
    A.data[:] = np.linalg.norm((p[a] - p[b]) * [0.17, 1.0, 0.63], axis=1) + 0.2
    dl, du = [dijkstra(A, indices=seeds, min_only=True) for seeds in [LOW, UP]]
    low = ease((du - dl + 1.7) / 3.4)
    # depth envelope of the lips and the inner lining of the cheek
    inside = ease((cx + 117.75 - 0.15 * bell(y, 1502, 5)) / 4.1)
    inside = np.maximum(inside, ease((1503.0 - y) / 9.0) * ease((cx + 116.1) / 4.0))
    z0 = PchipInterpolator(
        [1480, 1493, 1498, 1502, 1505, 1508, 1512, 1515, 1519, 1522, 1526, 1530],
        [-101, -108.0, -107.6, -105.0, -106.0, -109.0, -111.0, -109.9, -110.7, -113.6, -113.0, -112.0],
    )(np.clip(y, 1480, 1530))
    newz = z0 + 0.022 * r * r + inside * (14.2 - 4.0 * ease((r - 10.0) / 12.0))
    newy = y + 13.5 + (1.0 - 2.0 * low) * 1.64 * bell(y, 1515.0, 4.5)
    q = (
        ease((y - 1483.0) / 14.0)
        * ease((1532.0 - y) / 10.0)
        * ease((30.0 - r) / 11.0)
        * ease((-cx - 93.0) / 15.0)
        * m
    )
    u[:, 2] += (newz - u[:, 2]) * q
    u[:, 1] += (newy - u[:, 1]) * 0.95 * q
    # In median section, the inside of the chin folds over the lower lip.
    # Separate the two layers by intrinsic distance along the mucosa.
    ext = LOW[:11] + UP[:7]
    inner = LOW[11:] + UP[7:]
    de, di = [dijkstra(A, indices=seeds, min_only=True) for seeds in (ext, inner)]
    tissue = ease((de - di + 2.95) / 5.9)
    w = (
        ease((19.9 - r) / 6.0)
        * m
        * ease((-cx - 98.0) / 9.0)
        * ease((y - 1482.0) / 12.0)
        * ease((1536.0 - y) / 11.0)
    )
    phil = bell(y, 1519.0, 4.2)
    z1 = PchipInterpolator(
        [
            1479,
            1487,
            1493,
            1499,
            1502,
            1505,
            1508,
            1511,
            1512.8,
            1514.0,
            1515,
            1516,
            1518,
            1520,
            1523,
            1526,
            1528,
            1531,
            1536,
        ],
        [
            -94,
            -104.0,
            -107.6,
            -107.5,
            -105.95,
            -105.6,
            -108.8,
            -110.86,
            -111.2,
            -110.5,
            -109.28,
            -110.6,
            -112.8,
            -113.6,
            -113.36,
            -112.27,
            -111.8,
            -112.0,
            -113.0,
        ],
    )(np.clip(y, 1479, 1536))
    z1 += 0.0205 * r * r + 1.32 * bell(y, 1515.0, 6.2) * ease((r - 10.0) / 8.0)
    z1 += (0.8 * np.clip(cx + 121.0, -2.0, 2.5)) * phil * (1.0 - low)
    z1 += tissue * (13.8 - 4.0 * ease((r - 9.0) / 11.0))
    u[:, 2] += (z1 - u[:, 2]) * w


def prepare(actor, goal, faces):
    from . import sportswear

    return {"lip": 0.12, "lateral": -1.5, "relax_mouth": True, **sportswear.prepare(actor)}


def tags(actor):
    from . import crew

    return crew.tags(actor)


def crown_flow(x, y, z):
    # Take the hair tie as the polar axis. The angular coordinate is
    # periodic, so the locks meet without a discontinuity at the nape.
    dx = x + 1.56
    dy = y - 1625.7 + 0.20 * (z - 64.0)
    r = np.sqrt(dx * dx + dy * dy)
    theta = np.arctan2(dx, dy)
    line = theta + 0.132 * np.sin(2.0 * theta + 0.011 * z) + 0.083 * np.cos(0.029 * z + 0.034 * r)
    line += 0.0141 * np.sin(12.0 * line + 0.067 * r) + 0.0122 * np.cos(0.113 * z + 3 * line)
    line += 0.017 * np.cos(0.101 * z - 0.08 * r + 4.0 * line) + 0.0067 * np.sin(
        0.144 * r + 0.103 * z - 14.0 * line
    )
    mask = ease((y - 1593.0 + 0.051 * z) / 35.0) * ease((z + 41.0) / 29.0)
    mask = np.maximum(mask, ease((z + 25.0) / 41.0) * ease((y - 1537.0) / 30.0))
    top = ease((y - 1662.0) / 26.0)
    mask = np.maximum(mask, top * ease((z + 83.0) / 32.0))
    locks = (
        np.cos(23.0 * line)
        + 0.65 * np.cos(36.0 * line + 0.019 * z)
        + 0.23 * np.sin(53.0 * line - 0.043 * z)
    )
    strand = np.sin(87.0 * line) + 0.56 * np.cos(149.0 * line - 0.018 * r) + 0.39 * np.cos(186.0 * line)
    return mask, r, line, locks, strand


def matte(x, y, z, old, albedo):
    mask, r, line, locks, strand = crown_flow(x, y, z)
    # Preserve a broad soft highlight. Avoid the abrupt skin-to-hair
    # switch that made the crown flash in a small arc behind the ear.
    value = 222.0 + 6.5 * np.cos(8.0 * line + 0.073 * r) + 3.8 * locks + 1.9 * strand
    value -= 5.1 * bell(y, 1694.0, 23.0)
    value += 6.2 * ease((30.0 - r) / 18.0)
    rough = np.clip(6.0 * np.rint(value / 6.0), 192.0, 240.0)
    low = 1659.4 - 0.72 * abs(x) - 0.77 * np.maximum(0.0, abs(x) - 46.0)
    front = ease((y - low) / 17.0) * ease((-z - 32.0) / 34.0)
    front *= ease((121.0 - albedo) / 55.0)
    # The front specular lobe breaks into curved locks. Its centre
    # follows the hair part without an arc at the atlas boundary.
    stripe = (x + 7.0) / (1.0 + 0.013 * np.maximum(y - 1635.0, 0.0))
    wave = np.sin(0.91 * stripe + 0.06 * z) + 0.57 * np.cos(0.37 * stripe - 0.083 * y)
    sheen = 196.0 + 6.0 * wave + 6.0 * bell(y, 1664.0, 22.0)
    front *= ease((1677.0 - y - 0.52 * (z + 92.0)) / 27.0)
    front = np.maximum(front, ease((y - low - 1.0) / 14.0) * ease((116.0 - albedo) / 55.0) * (1.0 - mask))
    covered = np.rint(old + front * (np.rint(sheen / 4.0) * 4.0 - old))
    return np.rint(covered + mask * (rough - covered))


def complexion(P, src):
    from .skin import shader

    x, y, z, pin, ao, _, _, _ = P.T
    local = P.copy()
    local[:, 0] -= 1.5
    local[:, 1] += 2.6
    local[:, 2] -= 10.8
    out = shader(local, src).astype(float)
    side = np.sign(x + 0.8)
    a = abs(x + 0.8)
    # The two corners sit in shadow. Follow the lip line around both sides,
    # independent of the UV split at the inner edge of the mouth.
    seam = 1527.43 + 0.72 * bell(a, 5.1, 3.78) - 0.68 * ease((a - 8.6) / 10.7) + 0.07 * np.sin(0.3 * x)
    dy = y - seam
    grain = np.sin(x * 3.18 + np.sin(z * 0.86 + y * 2.28)) + np.cos(
        4.36 * z + np.sin(x * 3.33 + y * 1.95)
    )
    # Keep the original pores, fine hair and cheek gradients in the
    # illuminated half. Broad illumination below the cheekbone is continuous
    # across the vertical seam under the temporal locks.
    temple = ease((-z - 46.0) / 32.0) * ease((y - 1486.0) / 26.0)
    front = temple * (1.0 - 0.44 * ease((a - 47.0) / 18.0) * ease((1590.0 - y) / 29.0))
    detail = ease((y - 1502.0) / 17.0) * ease((1660.0 - y) / 25.0) * ease((30.0 - z) / 18.0)
    out += front[:, None] * (src - out)
    out += (
        detail[:, None]
        * (1.0 - front[:, None])
        * (np.clip(src - out, -27.0, 22.0) * 0.324 + 0.61 * grain[:, None])
    )
    # Match exposed tendon tones at the turning edge of the neck.
    w = ease((y - 1392.0) / 21.0) * ease((1513.0 - y) / 24.0) * ease((18.0 - z) / 34.0)
    out += w[:, None] * (0.72 * (src - out) + grain[:, None] * 0.87)
    base = np.array([155.0, 121.0, 108.0]) + (2.45 * grain)[:, None]
    base *= (1.0 - 0.117 * ease((1520.0 - y) / 23.0) - 0.087 * ease((a - 14.0) / 20.0))[:, None]
    colour = base + 0.61 * np.clip(src - base, -20.0, 20.0)
    top = 6.61 + 1.42 * bell(a, 5.21, 4.53) - 0.15 * bell(a, 0.0, 2.1)
    bottom = 9.58 + 0.26 * np.sin(x * 0.22)
    arc = np.maximum(0.0, 1.0 - (a / 22.6) ** 1.76)
    edge = np.minimum(top * arc - dy, bottom * arc + dy)
    pigment = ease((edge + 1.64 + 0.16 * grain) / 3.7) * ease((23.48 - a) / 4.86)
    shade = bell(dy, 3.3, 3.9)
    ridges = np.sin(2.4 * x + 0.34 * dy + 0.58 * np.sin(x * 1.6 + dy * 0.51))
    tissue = (
        np.array([136.0, 83.0, 86.0])
        + (grain * 1.77 + ridges * 2.53 - 14.1 * shade - 9.2 * ease((a - 11.0) / 10.0))[:, None]
    )
    tissue += bell(dy, -3.1, 3.1)[:, None] * [15.0, 14.0, 17.0]
    gleam = bell(dy, -2.84 - 0.28 * ridges, 1.47) * bell(a, 5.1, 8.5)
    tissue += gleam[:, None] * (12.7 + 8.3 * ridges + 3.7 * grain)[:, None]
    upper = ease((dy + 0.5) / 2.0) * bell(dy, 3.3, 6.3)
    tissue += upper[:, None] * np.array([-7.0, -1.2, -6.0])
    colour += (tissue - colour) * pigment[:, None]
    shade = bell(dy, 0.0, 0.62 + 0.30 * ease((a - 12.0) / 7.0)) * ease((24.9 - a) / 5.8)
    end = bell(a, 18.9, 3.1) * bell(dy, 0.0, 1.82)
    deep = ease((z + 108.0 - 0.0203 * a * a) / 3.6) * ease((22.4 - a) / 2.7) * ease((5.9 - abs(dy)) / 3.1)
    key = np.maximum(np.maximum(0.76 * shade, 0.77 * end), deep)
    colour += key[:, None] * (np.array([62.0, 36.0, 37.0]) - colour)
    w = (
        ease((32.0 - a) / 9.0)
        * ease((1544.0 - y) / 7.0)
        * ease((y - 1506.0) / 11.0)
        * ease((-z - 55.0) / 27.0)
    )
    out += w[:, None] * (colour - out)
    # This UV island is shared with the rear wall of the mouth.
    lining = (
        ease((z + 101.0 - 0.018 * a * a) / 7.0)
        * ease((39.0 - a) / 12.0)
        * ease((20.0 - abs(y - 1527.4)) / 9.0)
    )
    out += lining[:, None] * (np.array([31.0, 17.0, 18.0]) - out)
    # Match the narrow wet line to the inner corner. Preserve the
    # tear duct, pigmentation and brow from the same UV island.
    xx = abs(x + 0.75)
    Y = y + np.sign(x) * 0.66
    outer = ease((xx - 12.5) / 6.4) * ease((45.0 - xx) / 6.0) * ease((-z - 63.0) / 12.0)
    upper = Y - (1598.98 - 0.029 * (xx - 30.8) ** 2)
    lower = Y - (1588.34 + 0.025 * (xx - 25.4) ** 2)
    lash = outer * bell(upper, 0.2, 1.44)
    wet = outer * bell(lower, 0.3, 1.2)
    duct = outer * bell(xx, 17.9, 1.84) * bell(Y, 1590.0, 2.48)
    out *= 1.0 - (0.23 * lash + 0.29 * wet + 0.23 * duct)[:, None]
    undernose = bell(y, 1551.0, 2.45) * bell(x, 0.0, 3.91) * ease((-z - 93.0) / 14.0)
    chin = bell(y, 1506.0, 6.1) * bell(x, 0.0, 15.0) * ease((-z - 78.0) / 14.0)
    out += chin[:, None] * 0.54 * (np.array([144.0, 114.0, 101.0]) - out)
    out += undernose[:, None] * (np.array([118.0, 85.0, 70.0]) - out) * 0.50
    # Restore fine naturally uneven temple edges. The part is swept back
    # towards the tie. Thin hairs break the opaque boundary ahead of the ear.
    angle = (y - 1590.0) * 0.24 + 0.002 * (y - 1590.0) ** 2
    flow = z - angle + 0.77 * np.sin(y * 0.092 + z * 0.14 + side * 0.86) + 0.19 * x
    thread = np.sin(0.44 * flow) + 0.76 * np.cos(1.37 * flow) + 0.37 * np.sin(3.2 * flow + 0.15 * y)
    edge = 1586.0 - 0.7 * (z + 41.0) + 3.6 * thread + 2.65 * np.sin(flow * 4.95)
    turn = (
        ease((a - 46.0) / 16.0)
        * ease((z + 87.0) / 18.0)
        * ease((-z - 15.0) / 20.0)
        * ease((1644.0 - y) / 29.0)
        * (1.0 - pin)
    )
    warm = np.array([134.0, 107.0, 95.0]) + (grain * 2.42)[:, None]
    warm += 0.25 * np.clip(src - warm, -32.0, 21.0)
    hair = np.array([25.0, 23.0, 26.0]) + (3.25 * thread + 1.75 * grain)[:, None]
    old = ease((76.0 - src[:, 0]) / 36.0)
    tip = ease((y - edge + 12.0) / 26.0)
    tip = np.maximum(tip, 0.51 * old * ease((y - 1552.0) / 30.0))
    mid = warm + (hair - warm) * tip[:, None]
    out += turn[:, None] * (mid - out)
    fleck = np.sin(
        17.17 * np.sin(0.75 * y + 1.06 * x) + 1.93 * z + 2.5 * np.sin(0.67 * x + 0.26 * z - 0.121 * y)
    )
    # Darken the recess between tragus and concha. The oval is measured
    # in the ear plane, tilting backwards from the lobule to the helix.
    dy = y - 1576.0
    depth = z + 11.5 - 0.147 * dy
    beam = np.sqrt((depth / 14.8) ** 2 + (dy / 23.1) ** 2)
    earlobe = bell(depth, 0.0, 7.45) * bell(dy, -17.0, 7.5)
    helix = bell(beam, 0.93, 0.17)
    concha = bell(depth, -2.5, 6.7) * bell(dy, -0.85, 8.6)
    anti = bell(beam, 0.59, 0.14) * ease((depth + 6.0) / 6.0) * ease((17.0 - dy) / 6.0)
    fold = bell(beam, 0.73, 0.19) * ease((dy + 12.0) / 7.0) * ease((depth + 12.0) / 7.0)
    inner = bell(depth, -6.6, 3.1) * bell(dy, -1.15, 4.5)
    wax = np.array([137.0, 99.0, 84.0]) + (1.7 * fleck + 1.2 * grain)[:, None]
    wax *= (
        1.0
        + 0.124 * helix
        + 0.097 * anti
        - 0.26 * fold
        - 0.28 * inner
        - 0.18 * concha
        + 0.062 * earlobe
        - 0.48 * ao
    )[:, None]
    wax += np.clip(src - wax, -29.0, 21.0) * 0.198
    rim = ease((1.245 - beam) / 0.251) * ease((a - 59.0) / 7.0) * ease((-z + 9.0) / 8.0)
    wax *= 1.0 - 0.29 * ease((dy - 12.0) / 13.0)[:, None]
    out += rim[:, None] * (wax - out)
    # Shadow along the ear attachment, wisps growing back over the top.
    root = (
        ease((y - 1593.0 + 0.028 * (z + 11.5) ** 2 + 1.4 * thread) / 10.0)
        * ease((z + 30.0) / 16.0)
        * ease((23.0 - z) / 15.0)
        * ease((a - 61.0) / 9.0)
    )
    out += root[:, None] * 0.74 * (hair - out)
    # Sparse strands follow the temple. Cool highlights stay on the hair
    # rather than continuing down the skin in front of the ear.
    temple = (
        ease((a - 40.0) / 11.0)
        * ease((y - 1550.0) / 24.0)
        * ease((1624.0 - y) / 22.0)
        * ease((-z - 27.0) / 25.0)
    )
    line = (
        z - 0.07 * (y - 1588.0) + 0.0019 * (y - 1570.0) ** 2 + 1.66 * np.sin(0.119 * z + 0.04 * y + side)
    )
    filament = np.sin(line * 2.13) + 0.46 * np.sin(line * 1.81 + 0.74 * side) + 0.4 * fleck
    hot = ease((src[:, 0] - 145.0) / 35.0)
    out += temple[:, None] * hot[:, None] * (np.array([129.0, 103.0, 92.0]) - out) * 0.67
    shadow = ease((a - 45.0) / 12.0) * ease((y - 1569.0 + 3.4 * filament) / 20.0)
    out += 0.21 * temple[:, None] * shadow[:, None] * (hair - out)
    # Blend below the side hair into the cheek under the eye.
    fade = (
        ease((1598.0 - y + 0.18 * z) / 22.0)
        * ease((y - 1526.0) / 30.0)
        * ease((a - 44.0) / 10.0)
        * ease((-z - 24.0) / 20.0)
    )
    out += fade[:, None] * 0.44 * (np.array([148.0, 116.0, 105.0]) + 2.12 * fleck[:, None] - out)
    # Continue the nape gradually under the ponytail. The two reference
    # panels do not meet on a flat horizontal cut below the hair.
    comb = x + 0.13 * side * (z - 20.0) + 1.46 * np.sin(0.056 * y + 0.13 * x) + 0.11 * y
    comb += 0.97 * np.sin(0.246 * x + 0.2 * z) - 0.48 * np.cos(0.39 * x + 0.056 * y + 0.21 * z)
    strand = np.sin(1.25 * comb) + 0.49 * np.sin(3.16 * comb) + 0.25 * np.cos(5.16 * comb)
    nape = ease((z + 12.0) / 25.0) * ease((y - 1436.0) / 21.0) * ease((1597.0 - y) / 24.0) * (1.0 - pin)
    line = 1518.3 + 0.0057 * x * x - 0.19 * (z - 41.0) + 1.38 * strand + 1.41 * np.sin(0.38 * comb)
    line += 1.34 * np.sin(0.162 * x + 0.22 * z) + 2.25 * np.cos(0.09 * comb) + 0.79 * fleck
    root = ease((y - line + 15.0) / 31.0)
    root += 0.13 * bell(y - line, -4.0, 14.0) * (strand + 0.63 * np.cos(0.67 * comb + 2.0 * strand))
    root = np.clip(root, 0.0, 1.0)
    value = 0.94 - 0.17 * bell(x, 0.0, 30.0) - 0.093 * bell(y, 1519.0, 23.0)
    under = np.array([137.0, 106.0, 89.0]) * value[:, None] + fleck[:, None] * 1.18
    under += root[:, None] * (hair + strand[:, None] * 2.58 - under)
    out += nape[:, None] * (under - out)
    # Sweep the crown into the narrow band. Suppress pale remnants of the
    # background that survived on the rear quarter-view of the hair cap.
    back, r, angle, locks, filaments = crown_flow(x, y, z)
    tone = 26.38 + 2.46 * locks + 3.17 * filaments + fleck
    tone += 2.11 * np.cos(6.0 * angle + 0.057 * r) + 0.97 * np.sin(17.0 * angle)
    tone += 4.0 * bell(y, 1670.0, 23.0) - 4.4 * ease((35.0 - r) / 20.0)
    base = tone[:, None] * np.array([0.97, 0.94, 1.08])
    base += 0.23 * np.clip(out - base, -18.0, 16.0)
    base += (1.96 * np.cos(0.227 * r + 0.188 * z + 0.26 * locks) + 0.86 * grain)[:, None]
    out += back[:, None] * (base - out)
    # Follow the sweep from the part over the forehead and soften
    # the bright projected highlights at the old forehead boundary.
    block = out[:, 0]
    region = ease((y - 1615.0) / 16.0) * ease((-z - 15.0) / 40.0) * ease((126.0 - block) / 58.0)
    roots = 1660.0 - 0.625 * a - 0.64 * np.maximum(0.0, a - 35.0)
    cap = ease((y - roots - 4.0) / 26.0) * ease((-z - 22.0) / 38.0)
    cap *= 0.49 + 0.51 * ease((a - 2.0) / 8.0)
    region = np.maximum(region, cap)
    slope = (x + 7.0) / (1.0 + 0.013 * np.maximum(0.0, y - 1635.0))
    strands = (
        np.sin(1.8 * slope + 0.11 * z)
        + 0.72 * np.cos(0.41 * slope - 0.056 * y)
        + 0.42 * np.sin(3.8 * slope + 0.087 * z)
    )
    val = np.clip((block - 31.0) * 0.49, -20.0, 11.0) + 31.0 + 3.67 * strands + 0.91 * grain
    tone = val[:, None] * [0.982, 0.947, 1.072]
    out += np.maximum(0.52 * region, 0.82 * cap)[:, None] * (tone - out)
    # Restore darker peripheral pigment from the reference portraits.
    falloff = (
        (0.054 + 0.042 * ease((a - 34.0) / 23.0))
        * ease((-z + 36.0) / 32.0)
        * ease((y - 1433.0) / 70.0)
        * ease((1661.0 - y) / 42.0)
    )
    out *= (1.0 - falloff)[:, None]
    from . import crew

    crew.colour(P, out)
    return np.uint8(np.clip(out + 0.5, 0, 255))


def style(actor, back, faces, result):
    from . import qiao_motion
    from .ponytail import arrange, ribbons, shape_tail

    arrange(actor, result["v"], faces)
    ribbons(actor, shape_tail(actor))
    from . import plumes

    plumes.place(actor)
    dress(actor, result)
    qiao_motion.retarget(actor)


def dress(actor, result):
    from . import crew, footwear, jersey, limbs, sportswear

    sportswear.fit(actor, result)
    crew.seam(actor)
    jersey.cut(actor)
    limbs.tune(actor)
    limbs.fist(actor)
    limbs.gesture(actor)
    footwear.fit(actor)


def costume(actor):
    from . import jersey

    jersey.tailor(actor)
