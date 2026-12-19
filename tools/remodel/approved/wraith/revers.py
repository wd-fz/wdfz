"""Rolled notched lapels and the panel of shirt visible between them."""

import numpy as np
from pupils.shape import bell, ease

from . import bind
from .linen import grid


def fold(q, side):
    # Roll to the underside before and after the two long stitched edges.
    # Wrist and waist never influence the top of a lapel.
    edge = q[5:25, 0 if side == 1 else -1] * [side, 1.0, 1.0]
    end = np.array(
        [
            (94, 1519, -107),
            (108, 1513, -108),
            (118, 1500, -111),
            (126, 1480, -109),
            (132, 1463, -105),
            (135, 1453, -101),
            (95, 1441, -127),
            (149, 1415, -94),
            (140, 1398, -101),
            (129, 1376, -105),
            (118, 1355, -111),
            (106, 1331, -115),
            (94, 1306, -121),
            (81, 1281, -129),
            (68, 1259, -132),
            (56, 1235, -139),
            (44, 1210, -144),
            (34, 1186, -146),
            (26, 1161, -144),
            (22, 1145, -141),
        ],
        float,
    )
    u = np.array(
        [
            0.0,
            0.0,
            0.0,
            0.034,
            0.121,
            0.235,
            0.352,
            0.466,
            0.582,
            0.704,
            0.811,
            0.902,
            0.97,
            1.0,
            1.0,
            1.0,
            0.974,
        ]
    )[None, :]
    lead = edge[:, None, :]
    # Let the revere sit proud of the chest and roll back at both edges.
    a = lead + (end[:, None, :] - lead) * u[:, :, None]
    x, y, z = a.transpose(2, 0, 1)
    span = np.maximum(0.0, end[:, 0] - edge[:, 0])[:, None]
    turn = ease((span - 4.0) / 29.0)
    x[:, :3] += np.array([0.7, -1.5, -1.3])
    z[:, :3] -= np.array([0.95, 3.5, 6.9])
    z[:, 3:] -= 7.65 * (1.0 - u[:, 3:])
    drape = (13.0 + 0.202 * span) * 4.0 * u * (1.0 - u)
    z -= drape * (0.12 + 0.88 * turn)
    z += turn * 1.24 * np.sin(0.021 * y + side * 2.3) * np.sin(u * np.pi)
    x[:, -4:] += np.array([-0.05, 1.4, 0.97, -0.25])
    z[:, -4:] += np.array([0.0, 1.35, 4.8, 7.22]) * (0.43 + 0.57 * turn)
    a *= np.array([side, 1.0, 1.0])
    return a, grid(len(a), a.shape[1] - 1)[:, ::-side]


def lapels(q):
    for side, x in [(1, 1670.0), (-1, 1858.0)]:
        w, f = fold(q, side)
        v = w.reshape(-1, 3)
        # Use arc length at both edges so that the revers do not stretch
        # the cloth at the corners of the notch.
        width = np.r_[0.0, np.linalg.norm(np.diff(w, axis=1), axis=2).mean(0).cumsum()]
        depth = np.r_[0.0, np.linalg.norm(np.diff(w, axis=0), axis=2).mean(1).cumsum()]
        uv = np.stack(
            np.meshgrid(x + 172.0 * width / width[-1], 503.0 + 353.0 * depth / depth[-1]), axis=-1
        ) / [2048.0, 1024.0]
        yield v, f, uv.reshape(-1, 2), *bind.trunk(v)


def plain(v, f):
    return v, f, np.full((len(v), 2), 0.5), *bind.trunk(v)


def shirt():
    y = np.array(
        [
            1524.0,
            1514.0,
            1503.0,
            1485.0,
            1458.0,
            1424.0,
            1381.0,
            1336.0,
            1291.0,
            1222.0,
            1151.0,
            1115.0,
            1065.0,
            982.0,
            904.0,
        ]
    )[:, None]
    cx = np.array([0.0, 6.0, 9.0, 11.0, 14.0, 42.0, 62.0, 83.0])
    x = np.r_[-cx[:0:-1], cx][None, :]
    x = x * (1.0 - 0.46 * ease((1178.0 - y) / 141.0))
    c = ease((1521.0 - y) / 48.0)
    z = -116.0 + 0.0047 * x * x + 2.1 * c * np.cos(x * 0.12 + 0.029 * y)
    z -= bell(x, 0.0, 12.0) * 3.1
    z += np.array([0.0, 0.4, 0.1, 2.0, 0.8, 0.0, 0.0, 0.0, 0.0])[np.abs(np.arange(-7, 8))]
    z += 8.0 * ease((1104.0 - y) / 124.0) + 4.0 * (1.0 - c)
    z -= 0.00154 * x * x * ease((y - 1477.0) / 42.0)
    py = (
        y
        - 34.0 * ease((abs(x) - 32.0) / 51.0) * ease((y - 1410.0) / 113.0)
        + 3.0 * c * np.sin(0.078 * x + 0.0071 * y)
    )
    # Dress shirt has a curved throat and an unfastened notch above the first stud.
    upper = ease((y - 1470.0) / 54.0)
    py += upper * (-19.0 + 9.0 * ease(abs(x) / 31.0))
    z += upper * 2.6
    panel = np.stack([x + 0.0 * y, py, z], axis=-1)
    yield plain(panel.reshape(-1, 3), grid(len(y), 14)[:, ::-1])
    for side in [1, -1]:
        s = np.linspace(0.0, 1.0, 6)[None, :]
        r = np.linspace(0.0, 1.0, 6)[:, None]
        x = 6.2 + 60.8 * s + (23.0 - 21.4 * s) * r + 1.7 * np.sin(np.pi * s)
        py = 1509.7 + 10.0 * s - 51.0 * r + 38.0 * s * r + 3.0 * np.sin(np.pi * s)
        z = -118.0 + 0.0044 * x * x - 9.1 * np.sin(np.pi * s) - 6.0 * r
        z += s**3 * 8.1 - 1.5 * np.sin(3.8 * r + side * 1.03)
        z += 0.83 * bell(r, 1.0, 0.11)
        pts = np.stack([side * x, py, z], axis=-1)
        yield plain(pts.reshape(-1, 3), grid(len(r), 5)[:, ::-side])
    yield yoke()


def yoke():
    # The closed bottom of this dark inner collar stays below the
    # lowest edge of the neck, including the roll-call close-up.
    n = 28
    phi = np.arange(n) * 2.0 * np.pi / n
    c = np.cos(phi)
    s = np.sin(phi)
    back = ease((0.6 - c) / 1.1)
    band = np.array([0.0, 0.22, 0.79, 0.95, 1.0])[:, None]
    y = 1465.0 + band * (34.0 + 46.0 * back)
    radius = np.array([60.0, 72.0, 75.0, 76.0, 74.0])[:, None]
    radius = radius + back * 7.0
    q = np.stack([s * radius, y, -29.0 - c * radius], axis=-1)
    f = grid(5, n)
    f = f // (n + 1) * n + f % (n + 1) % n
    k = np.arange(n)
    v = np.vstack([q.reshape(-1, 3), [0.0, 1455.0, -29.0]])
    f = np.vstack([f, np.c_[k, (k + 1) % n, np.full(n, len(v) - 1)]])
    return plain(v, f)


def backing(shell):
    # Dark facing just inboard of each rear tail. It is visible through
    # the front opening with two-sided lighting, even with shadows off.
    rows = np.array([37, 39, 41, 43, 45, 47, 49, 51, 53, 55, 57, 59])
    for side in [1, -1]:
        q = shell[0][rows[:, None] * 69 + 34 - side * np.array([0, 2, 4])[None, :]].copy()
        q[:, 0, 0] = 0.28 * side
        q[:, :, 2] -= 16.0
        q[-1, :, 1] -= 1.8
        v = q.reshape(-1, 3)
        uv = np.stack(
            np.meshgrid(np.linspace(868.0, 889.0, 3), np.linspace(1848.0, 2029.0, len(rows))),
            axis=-1,
        )
        yield (
            v,
            grid(len(rows), 2)[:, ::-side],
            uv[:, :, ::-1].reshape(-1, 2) / [2048.0, 1024.0],
            *bind.trunk(v),
        )
