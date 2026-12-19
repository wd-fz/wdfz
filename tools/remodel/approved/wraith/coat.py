"""An open overcoat cut from the collar turn to the vent and sleeve seams."""

import numpy as np
from pupils.shape import bell, ease
from scipy.interpolate import PchipInterpolator

from .linen import grid


def panel_profile():
    # Width, half-depth, Z offset, clear chest, front/shoulder/back height.
    collar = np.array(
        [
            (106, 104, -26, 59, 1499, 1519, 1548),
            (108, 105, -27, 64, 1506, 1544, 1579),
            (110, 106, -27, 66, 1510, 1554, 1591),
            (113, 109, -27, 68, 1511, 1557, 1594),
            (117, 111, -26, 69, 1510, 1556, 1593),
            (121, 113, -24, 69, 1507, 1547, 1581),
            (126, 116, -21, 68, 1503, 1536, 1562),
            (145, 123, -16, 63, 1497, 1528, 1543),
            (157, 129, -12, 58, 1484, 1516, 1527),
            (161, 132, -9, 53, 1466, 1496, 1504),
            (163, 135, -7, 48, 1448, 1475, 1481),
            (164, 136, -4, 44, 1431, 1454, 1459),
            (164, 137, -2, 40, 1413, 1433, 1437),
            (162, 138, 0, 36, 1395, 1412, 1415),
            (159, 139, 1, 31, 1377, 1391, 1393),
            (157, 139, 2, 27, 1358, 1369, 1371),
            (154, 139, 3, 24, 1337, 1345, 1347),
            (153, 139, 4, 22, 1315, 1320, 1321),
            (154, 140, 5, 21, 1294, 1296, 1296),
        ],
        float,
    )
    y = np.r_[np.linspace(1270.0, 322.0, 39), 298.0, 281.0, 272.0, 268.0, 266.0, 267.0, 273.0]
    ref = np.array(
        [
            (266, 266, 216, 2, 51),
            (464, 244, 200, 1, 37),
            (732, 207, 177, 0, 24),
            (854, 177, 159, 0, 19),
            (957, 170, 148, 1, 17),
            (1074, 166, 145, 2, 17),
            (1165, 159, 141, 5, 16),
            (1260, 155, 140, 6, 19),
            (1296, 154, 140, 5, 21),
        ]
    )
    base = PchipInterpolator(ref[:, 0], ref[:, 1:], axis=0)(y)
    base[-3:, :2] -= np.array([[2.0, 2.0], [5.0, 5.0], [8.0, 8.0]])
    return np.vstack([collar, np.c_[base, y, y, y]])


def warp(theta, y):
    # Long loose folds follow the grain down to an uneven, dirty hem.
    phi = theta + 0.018 * np.sin(y * 0.0103 + theta * 3.0) + 0.014 * np.sin(6.0 * theta + y * 0.008)
    length = ease((1342.0 - y) / 800.0)
    drape = length * (
        4.2 * np.cos(11.0 * phi) + 3.0 * np.cos(18.0 * phi + 0.48) + 1.3 * np.sin(27.0 * phi + 0.75)
    )
    drape += 1.66 * np.sin(13.0 * phi + 1.7) + 1.15 * np.sin(7.0 * phi + 4.0)
    ease_in = ease((1500.0 - y) / 92.0)
    drape += 1.72 * np.sin(9.0 * theta - 0.0071 * y + 1.4) * ease_in
    n = np.abs(theta)
    pocket = bell(n, 1.0, 0.29) * bell(y, 989.0, 156.0)
    drape += pocket * (3.1 * np.sin(0.073 * y + 3.4 * n) - 3.1)
    rag = ease((364.0 - y) / 96.0) * (
        4.8 * np.sin(theta * 4.0) + 3.06 * np.cos(theta * 11.0) + 0.94 * np.sin(theta * 25.0)
    )
    return drape, rag


def shell(table=None):
    if table is None:
        table = panel_profile()
    cols = 68
    k = np.arange(cols + 1)[None, :]
    u = np.minimum(k, cols - k)
    rx, rz, zc, gap, hf, hs, hb = table.T[:, :, None]
    a0 = np.arcsin(gap / rx)
    alpha = np.where(
        u <= 16.0, a0 + (np.pi * 0.5 - a0) * u / 16.0, np.pi * 0.5 + (u - 16.0) * np.pi / 36.0
    )
    theta = np.where(k > cols * 0.5, -alpha, alpha)
    y = (
        hs
        + (hf - hs) * np.maximum(0.0, 1.0 - u / 16.0) ** 1.38
        + (hb - hs) * np.maximum(0.0, (u - 16.0) / 18.0) ** 1.22
    )
    drape, rag = warp(theta, y)
    drape[:6] *= 0.47
    x = (rx + drape) * np.sin(theta)
    z = zc - (rz + drape) * np.cos(theta)
    # Leave clearance at the nape for the upward roll-call close-up.
    nape = ease((u - 16.0) / 10.0) * ease((y - 1480.0) / 76.0)
    z += 13.0 * nape
    y -= 22.0 * nape
    y += rag
    q = np.stack([x, y, z], axis=-1)
    f = grid(len(q), cols).reshape(-1, cols, 2, 3)
    # Remove true armholes. The raw duplicate loops keep their UV seams
    # but take identical positions and joint weights from this edge.
    edges = []
    for i in [16, 52]:
        l, r = i - 4, i + 4
        begin, end = 8, 18
        f[begin:end, l:r] = -1
        ids = np.arange(len(q) * (cols + 1)).reshape(len(q), cols + 1)
        edge = np.r_[
            ids[begin, i:r],
            ids[begin:end, r],
            ids[end, r:l:-1],
            ids[end:begin:-1, l],
            ids[begin, l:i],
        ]
        edges.append(edge)
    T = f.reshape(-1, 3)
    return q, T[T[:, 0] >= 0, ::-1], edges


def sleeve(cut, sign):
    count = len(cut)
    phi = np.linspace(0.0, np.pi * 2.0, count + 1)
    c = np.cos(phi)
    s = np.sin(phi)
    edge = cut[(np.arange(count + 1) * sign) % count]
    start = edge * [sign, 1.0, 1.0]
    tilt = (c + 1.0) / 2.0
    end = np.stack([221.0 + 55.0 * c, 1250.0 + 0.0 * c, 67.0 * s], axis=-1)
    shoulder = start + np.c_[13.0 + 48.0 * tilt, 7.0 - 1.7 * tilt, -1.0 * s]
    elbow = end + np.c_[-2.0 + 6.0 * tilt, 20.0 + 160.0 * tilt, 5.0 * s]
    x = np.array([0.0, 0.043, 0.095, 0.17, 0.27, 0.38, 0.50, 0.61, 0.72, 0.82, 0.91, 1.0])[
        :, None, None
    ]
    y = 1.0 - x
    upper = y**3 * start + 3.0 * x * y * y * shoulder + 3.0 * x * x * y * elbow + x**3 * end
    u = np.array(
        [
            [1227, 223, 0, 56, 68],
            [1203, 224, 1, 57, 68],
            [1188, 224, 2, 54, 66],
            [1171, 224, 3, 57, 68],
            [1156, 224, 0, 55, 67],
            [1139, 224, -2, 57, 66],
            [1117, 225, -5, 56, 66],
            [1092, 227, -10, 55, 63],
            [1066, 229, -14, 54, 62],
            [1040, 231, -18, 54, 60],
            [1015, 233, -22, 53, 59],
            [991, 234, -26, 53, 59],
            [977, 235, -29, 53, 60],
            [967, 235, -30, 52, 60],
            [963, 235, -30, 51, 59],
            [962, 235, -30, 47, 55],
            [965, 235, -30, 44, 52],
            [977, 235, -29, 43, 51],
        ],
        float,
    )
    h, cx, cz, rx, rz = u.T[:, :, None]
    lower = np.stack([cx + rx * c, h + 0.0 * c, cz + rz * s], axis=-1)
    q = np.vstack([upper, lower])
    height = q[:, :, 1].copy()
    pleat = (
        np.sin(5.0 * phi + height * 0.012 + sign) * 1.48 + np.sin(9.0 * phi - height * 0.013) * 0.98
    )
    pinch = bell(height, 1167.0, 63.0)
    d = (
        np.sin(0.128 * height + 3.0 * c + sign) * 4.45 + np.cos(8.0 * phi + 0.061 * height) * 1.71
    ) * pinch
    d += pleat + 1.4 * np.sin(4.0 * phi - 0.016 * height)
    d[:6] *= np.linspace(0.0, 1.0, 6)[:, None]
    q[:, :, 0] += d * c
    q[:, :, 2] += d * s
    q[:, :, 1] += pinch * 5.0 * np.cos(3.0 * phi + height * 0.013)
    q[:, :, 1] += bell(height, 970.0, 67.0) * (2.2 * np.sin(4.0 * phi) - 3.0 * c)
    q *= np.array([sign, 1.0, 1.0])
    q[0] = edge
    q[:, -1] = q[:, 0]
    return q, grid(len(q), count)[:, ::-sign]


def vent(q, t):
    # A kick pleat starts below the seat. The two tails can now follow
    # opposite thighs without stretching one centre-back triangle.
    v = q.reshape(-1, 3).copy()
    a = np.arange(36, len(q)) * q.shape[1] + 34
    b = np.arange(len(a)) + len(v)
    u = np.vstack([v, v[a]])
    h = ease((870.0 - u[:, 1]) / 130.0)
    u[a, 0] += h[a] * 0.128
    u[b, 0] -= h[b] * 0.128
    left = v[t, 0].mean(1) < 0.0
    table = np.arange(len(v))
    table[a] = b
    faces = np.where(left[:, None], table[t], t)
    return u, faces
