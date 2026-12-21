"""Zipper, two spread wings of the collar and a turned hem at each pocket."""

import numpy as np
from echo import notions
from pupils.shape import bell, ease, unit
from scipy.interpolate import PchipInterpolator
from wraith import bind, stitch
from wraith.linen import grid

# Two sides of an unzipped, turned-up track collar. They meet at
# the nape and are intentionally pressed to different heights in front.
OPEN = np.array(
    [
        [2.13, 1388.0, -133.5],
        [12.0, 1411.0, -133.2],
        [27.0, 1431.0, -134.4],
        [45.0, 1452.0, -133.7],
        [54.0, 1470.0, -124.4],
        [62.0, 1492.0, -108.1],
        [69.0, 1511.0, -85.3],
        [80.0, 1536.0, -59.0],
        [86.0, 1549.0, -23.0],
        [79.0, 1551.0, 7.0],
        [61.0, 1552.0, 39.0],
        [31.0, 1551.0, 55.0],
        [0.0, 1552.0, 59.0],
    ]
)
EDGE = np.array(
    [
        [9.5, 1386.1, -132.1],
        [26.0, 1414.0, -135.1],
        [52.1, 1438.0, -136.4],
        [81.0, 1445.0, -134.6],
        [119.0, 1437.0, -118.1],
        [121.0, 1444.0, -109.5],
        [118.0, 1465.0, -94.4],
        [113.0, 1507.0, -65.1],
        [114.0, 1527.0, -25.0],
        [109.0, 1530.0, 16.0],
        [85.0, 1533.0, 55.0],
        [54.0, 1534.0, 78.0],
        [0.0, 1535.0, 88.0],
    ]
)


def collar(coat, side):
    i = np.arange(len(EDGE))
    t = np.linspace(0.0, i[-1], 26)
    arch = PchipInterpolator(i, OPEN, axis=0)(t)
    lip = PchipInterpolator(i, EDGE, axis=0)(t)
    drift = bell(t, 4.54, 1.98) * ease(t / 3.4) * ease((12.0 - t) / 4.0)
    lip[:, 1] += drift * side * 3.9
    arch[:, 1] -= side * drift * 2.7
    direct = unit(np.cross(np.gradient((arch + lip) * 0.5, axis=0), lip - arch))
    direct[-1, 0] = 0.0
    u = np.array([0.0, 0.049, 0.128, 0.313, 0.577, 0.77, 0.901, 0.964, 1.0])
    q = arch[:, None, :] + (lip - arch)[:, None, :] * u[None, :, None]
    rise = np.array([-1.41, 1.34, 1.71, 3.31, 4.9, 2.61, 2.18, 1.21, -1.83])
    q += direct[:, None, :] * (rise[None, :, None] * (0.24 + 0.76 * ease(t / 2.6))[:, None, None])
    q[:, :, 0] *= side
    q[-1, :, 0] = 0.0
    v = q.reshape(-1, 3)
    f = grid(len(q), len(u) - 1)[:, ::side]
    uv = stitch.island(
        q, 1702.0 if side > 0 else 1776.0, 1764.0 if side > 0 else 1838.0, 871.0, 1016.0
    )
    # Turn the inner edge down onto the back yoke. Its last row
    # follows the rounded shoulder seam with a small sewn allowance.
    base = coat[0][: 41 * 69].reshape(-1, 69, 3)
    arc = np.arange(len(q))
    tail = np.array(
        [
            0.0,
            1.0,
            2.0,
            4.0,
            6.0,
            9.0,
            11.0,
            14.0,
            17.0,
            20.0,
            22.0,
            24.0,
            26.0,
            28.0,
            30.0,
            32.0,
            34.0,
        ],
        int,
    )
    apron = base[2, tail if side == 1 else 68 - tail].copy()
    apron[:, 1] += 1.86
    apron[:, 2] -= 3.45 * ease((5.0 - tail) / 5.0)
    apron[-1, 0] = 0.0
    facing = base[15:6:-1, 0 if side == 1 else -1].copy()
    facing[:, 2] -= 1.62
    facing[:, 0] += side * 1.67
    apron = np.vstack([facing, apron])
    index = np.arange(len(v), len(v) + len(apron))
    turn = np.c_[index, arc * len(u)].ravel()[grid(len(apron), 1)]
    v = np.vstack([v, apron])
    f = np.vstack([f, turn[:, ::side]])
    under = uv[arc * len(u)].copy()
    under[:, 0] -= 0.00342
    return v, f, np.vstack([uv, under]), *bind.trunk(v)


def extras(coat):
    tape, f, uv, *_ = notions.tape(coat)
    yield tape, f, uv, *bind.trunk(tape)
    yield collar(coat, 1)
    yield collar(coat, -1)
    for item, change in (
        (notions.lining(), [0.0, 89.0, 0.0]),
        (notions.button((1.6, 1376.8, -134.34), -0.105, True), [0.0, 0.0, 0.0]),
        (notions.pull(), [1.07, 102.84, -7.44]),
    ):
        v, f, u, *_ = item
        v += change
        yield v, f, u, *bind.trunk(v)


def pocket(coat, side):
    # Develop the welt on the actual wrinkled cloth. Interpolate
    # over the triangles underneath it instead of assuming a cylinder.
    v, f = coat[:2]
    triangles = v[f]
    mid = triangles.mean(1)
    area = (mid[:, 0] * side > 71.0) & (mid[:, 2] < -18.0) & (abs(mid[:, 1] - 1108.0) < 167.0)
    tri = triangles[area]
    a = np.linspace(0.0, 1.0, 14)[:, None]
    band = np.array([-7.41, -5.34, -3.2, -1.2, 4.81, 6.72])[None, :]
    x = side * (109.6 + a * 25.3 + 1.44 * np.sin(a * 6.8 + side) + band)
    y = 1202.0 - a * 186.0 + band * 0.14 + float(side) * 4.91
    uv = np.stack([x, y], axis=-1).reshape(-1, 2)
    d = tri[None, :, :, :2] - uv[:, None, None, :]
    b = np.roll(d, 1, axis=2)
    w = np.roll(d[:, :, :, 0] * b[:, :, :, 1] - d[:, :, :, 1] * b[:, :, :, 0], 1, axis=2)
    inside = (w.min(2) > -1e-8) | (w.max(2) < 1e-8)
    row, col = np.nonzero(inside)
    if len(row) != len(uv):
        raise ValueError("lost the side welt")
    z = (w[row, col] * tri[col, :, 2]).sum(1) / w[row, col].sum(1)
    roll = np.array([2.11, 3.75, 3.27, 5.84, 4.42, 2.16])[None, :]
    lift = (
        roll * (0.73 + 0.27 * np.sin(a * np.pi))
        + 1.27
        + 3.28 * bell(a, 0.717, 0.121)
        + 2.83 * ease((a - 0.79) / 0.21)
    )
    q = np.stack([x, y, z.reshape(x.shape) - lift], axis=-1)
    f = grid(len(q), 5)[:, ::-side]
    tex = stitch.island(
        q, 1873.0, 2041.0, 519.0 if side > 0 else 659.0, 642.0 if side > 0 else 784.0
    )
    v = q.reshape(-1, 3)
    return v, f, tex, *bind.trunk(v)
