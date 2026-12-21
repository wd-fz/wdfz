"""Lapel facings, collar, yoke and outer pockets for the garage coat."""

import numpy as np
from pupils.shape import ease
from wraith import bind, chart, revers, stitch, throat
from wraith.linen import grid


def neck(a):
    from meshutil import vertex_normals, weld

    p = a.parts[5]
    v = throat.neck(p["POSITION"].astype(float) * 1000.0)
    f = p["indices"].astype(int)
    u, t, b = weld(v, f, 0.0002)
    chart.install(p, v, f, p["TEXCOORD_0"].astype(float), vertex_normals(u, t)[b])
    throat.pivot(a, 5)


def inside():
    # Crop the shirt to the closed placket rather than layering it inside
    # the buttoned part of the coat.
    bib, left, right, _ = list(revers.shirt())
    q = bib[0][:135].reshape(9, 15, 3).copy()
    q[:, :, 1] -= 6.0
    v = q.reshape(-1, 3)
    yield v, grid(9, 14)[:, ::-1], stitch.island(q, 1651.0, 1829.0, 774.0, 904.0), *bind.trunk(v)
    for side, (s, f, *_) in zip((1, -1), (left, right)):
        s = s.copy()
        s[:, 1] -= 6.0
        x = 1841.0 if side > 0 else 1938.0
        yield s, f, stitch.island(s.reshape(6, 6, 3), x, x + 86.0, 773.0, 859.0), *bind.trunk(s)
    yield stand()


def stand():
    # A rounded folded stand follows the underside of the tilted jaw.
    # Leave the front low enough for the chin to pass when it swings.
    n = 26
    a = np.arange(n) * 2.0 * np.pi / n
    c = np.cos(a)
    side = np.sin(a)
    back = ease((0.71 - c) / 0.96)
    front = ease((c - 0.48) / 0.41)
    lift = 39.8 + 54.11 * back - 3.7 * c + 1.6 * np.sin(3.0 * a)
    h = np.array([0.0, 0.31, 0.83, 0.986, 1.0, 0.916])[:, None]
    radius = np.array([62.0, 72.0, 73.0, 72.0, 74.2, 77.1])[:, None]
    radius = radius + back * 4.26 - 1.42 * front * ease(h / 0.77)
    radius += 1.39 * np.sin(5.0 * a + 0.46 * h) + 1.09 * np.sin(7.0 * a - 1.72 * h)
    y = 1465.0 + lift * h
    q = np.stack([side * radius, y, -29.0 - c * radius], axis=-1)
    v = np.vstack([q.reshape(-1, 3), [0.0, 1455.0, -29.0]])
    f = grid(len(h), n)
    f = f // (n + 1) * n + f % (n + 1) % n
    k = np.arange(n)
    f = np.vstack([f, np.c_[k, (k + 1) % n, np.full(n, len(v) - 1)]])
    rings = np.linspace(0.29, 1.0, len(h))[:, None, None]
    uv = np.vstack([(np.c_[side, c] * rings).reshape(-1, 2), [0.0, 0.0]])
    return v, f, (uv * [20.0, 13.0] + [296.0, 288.0]) / [2048.0, 1024.0], *bind.trunk(v)


def lapel(side):
    # Inner rolling edge and outer notch. The two sloping edges meet
    # beneath the shirt collar. Give the lower leaf a shorter overhang.
    markers = np.array(
        [
            [78, 1522, -102, 98, 1537, -73],
            [69, 1516, -116, 115, 1522, -88],
            [61, 1507, -125, 124, 1503, -101],
            [53, 1495, -132, 133, 1481, -108],
            [47, 1480, -137, 142, 1454, -111],
            [41, 1467, -139, 149, 1436, -112],
            [37, 1456, -141, 87, 1432, -133],
            [33, 1440, -141, 102, 1411, -121],
            [26, 1424, -141, 92, 1399, -134],
            [19, 1406, -140, 74, 1385, -136],
            [11, 1383, -140, 54, 1366, -139],
            [6, 1364, -139, 32, 1346, -141],
            [3, 1347, -139, 14, 1335, -141],
            [2, 1336, -139, 7, 1330, -141],
        ],
        float,
    )
    s = np.array([0.0, 0.02, 0.088, 0.22, 0.39, 0.59, 0.75, 0.89, 0.987, 1.0])[None, :, None]
    p = markers[:, None, :3] * (1.0 - s) + markers[:, None, 3:] * s
    span = ease((markers[:, 1] - 1333.0) / 106.0)[:, None]
    v = s[:, :, 0]
    p[:, :, 2] -= span * (7.29 * np.sin(v * np.pi) + 3.25 * np.sin(2.0 * v * np.pi))
    p[:, :, 2] += span * 2.64 * (ease((v - 0.9) / 0.097) + ease((0.08 - v) / 0.08))
    p[:, :, 2] += span * np.sin(0.045 * p[:, :, 1] + side) * 1.12
    # Roll each wing down over the shoulder, keep the tip close
    # to the actual chest even where the body curves sharply away.
    inner = np.array([0.0, 1.0, 3.0, 2.0, 2.0, 3.0, 3.0, 3.0, 2.0, 2.0, 3.0, 1.0, 1.6, 2.0])[
        :, None
    ]
    outer = np.array([2.0, 14.0, 18.5, 21.0, 28.0, 32.0, 2.0, 5.0, 8.0, 3.0, 3.0, 5.0, 4.4, 5.0])[
        :, None
    ]
    p[:, :, 2] += inner * (1.0 - v) + outer * v**1.72
    allowance = np.array(
        [0.7, 0.9, 1.26, 2.37, 1.31, 1.8, 2.9, 3.74, 1.9, 0.71, 1.14, 1.54, 1.01, 0.71]
    )
    if side < 0.0:
        allowance += np.array(
            [2.54, 2.88, 1.27, 1.48, 0.81, 0.68, 0.25, -1.5, -1.0, 0.0, 0.67, 1.2, 0.76, 0.84]
        )
    p[:, :, 2] -= allowance[:, None]
    p[:, :, 0] *= side
    p[:, :, 1] += side * 1.18 * span * v
    return p, grid(len(p), p.shape[1] - 1)[:, ::-side]


def facings():
    for side, u in [(1, 1651.0), (-1, 1846.0)]:
        s, f = lapel(side)
        v = s.reshape(-1, 3)
        # Parameterise each column by distance to keep the notch sharp.
        delta = np.linalg.norm(np.diff(s, axis=0), axis=-1)
        d = np.vstack((np.zeros(s.shape[1]), np.cumsum(delta, axis=0)))
        uv = np.stack(
            [np.linspace(u, u + 176.0, s.shape[1]) + np.zeros_like(d), 501.0 + 252.0 * d / d[-1]],
            axis=-1,
        )
        yield v, f, uv.reshape(-1, 2) / [2048.0, 1024.0], *bind.trunk(v)
