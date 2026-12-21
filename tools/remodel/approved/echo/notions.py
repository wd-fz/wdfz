"""Folded tracksuit collar, continuous tape and small raised hardware."""

import numpy as np
from pupils.shape import bell, ease, unit
from scipy.interpolate import CubicSpline
from tutor import jacket
from wraith import stitch
from wraith.linen import grid


def tape(coat):
    line = coat[0][: 41 * 69].reshape(-1, 69, 3)[16:39, 0].copy()
    line[0, 1] += 2.44
    line[0, 2] -= 2.21
    x = np.array([-7.74, -4.37, -2.1, 0.0, 2.1, 4.37, 7.74])
    z = np.array([-0.17, 1.37, 2.01, 1.61, 2.01, 1.37, -0.17])
    q = line[:, None, :] + np.stack([x, np.zeros(len(x)), -z - 2.17], axis=-1)
    v = q.reshape(-1, 3)
    return (
        v,
        grid(len(q), len(x) - 1)[:, ::-1],
        stitch.island(q, 1661.0, 1691.0, 870.0, 1017.0),
        *jacket.trunk(v),
    )


# Sewn edges of a ribbed stand collar. The zipper comes up the open
# front and rolls out over the shoulder, with a double turn at the lip.
INNER = np.array(
    [
        [3.3, 1285, -128.1],
        [9.0, 1307, -135.6],
        [25.0, 1331, -140.2],
        [52.0, 1345, -142.0],
        [79.0, 1349, -134.0],
        [103.0, 1348, -121.0],
        [103.0, 1361, -107.0],
        [97.0, 1376, -84.0],
        [89.0, 1395, -61.0],
        [81.0, 1406, -32.0],
        [81.0, 1407.0, -8.0],
        [76.0, 1407.0, 23.0],
    ]
)
OUTER = np.array(
    [
        [7.9, 1280, -126.2],
        [20.0, 1297, -130.1],
        [43.0, 1315, -136.2],
        [68.0, 1323, -130.3],
        [91.0, 1325, -116.0],
        [113.0, 1331, -103.0],
        [116.0, 1341, -94.0],
        [118.0, 1355, -80.0],
        [121.0, 1369, -61.0],
        [119.0, 1381, -33.0],
        [112.0, 1387.0, -11.0],
        [98.0, 1395.0, 16.0],
    ]
)


def lapel(side):
    d = np.arange(len(INNER))
    u = np.linspace(0.0, d[-1], 23)
    edge = CubicSpline(d, INNER, bc_type="natural")(u)
    base = CubicSpline(d, OUTER, bc_type="natural")(u)
    bend = np.gradient((edge + base) * 0.5, axis=0)
    normal = unit(np.cross(bend, base - edge))
    a = np.array([0.0, 0.018, 0.075, 0.136, 0.241, 0.48, 0.79, 0.943, 1.0])
    q = edge[:, None, :] + (base - edge)[:, None, :] * a[None, :, None]
    # Air inside the turn, a bright welt on the outer lip.
    puff = np.array([-1.1, 0.4, 1.68, 1.42, 1.79, 3.3, 2.26, 1.07, -0.31])
    q += normal[:, None, :] * (puff[None, :, None] * (0.4 + 0.56 * ease(u / 2.22))[:, None, None])
    q[:, :, 0] *= side
    q[:, :, 1] += bell(u, 8.1, 1.9)[:, None] * (4.5 - 3.73 * side) * a[None, :]
    t = grid(len(u), len(a) - 1)
    if side < 0:
        t = t[:, ::-1]
    uv = stitch.island(
        q, 1702.0 if side > 0 else 1776.0, 1764.0 if side > 0 else 1838.0, 871.0, 1016.0
    )
    v = q.reshape(-1, 3)
    return v, t, uv, *jacket.trunk(v)


def lining():
    # The dark underside closes the view toward the ground past the throat.
    a = np.linspace(0.0, 2.0 * np.pi, 24, endpoint=False)
    v = np.c_[109.0 * np.sin(a), 1313.1 + 4.17 * np.cos(a), -8.0 - 99.0 * np.cos(a)]
    v = np.vstack([v, [0.0, 1304.0, -7.0]])
    f = np.c_[np.arange(24), np.full(24, 24), np.roll(np.arange(24), -1)]
    uv = (v[:, [0, 2]] * 0.23 + [1895.0, 992.0]) / [2048.0, 1024.0]
    return v, f, uv, *jacket.trunk(v)


def extras(coat):
    yield tape(coat)
    yield lapel(1)
    yield lapel(-1)
    yield lining()
    yield from hardware()


def hardware():
    # The pale shirt buttons share a little disk island. Place the
    # attachment side first, then the bevel and the polished face.
    for x, y, z, tilt in [(-0.67, 1351.0, -130.94, -0.12), (-0.62, 1317.0, -120.44, -0.385)]:
        yield button((x, y, z), tilt, False)
    yield button((0.5, 1274.11, -127.33), 0.0, True)
    yield pull()


def button(center, tilt, slider):
    n = 8 if slider else 9
    a = np.arange(n) * 2.0 * np.pi / n
    r = np.array([1.0, 0.98, 0.69]) if slider else np.array([1.0, 0.76])
    depth = np.array([0.0, -2.47, -4.31]) if slider else np.array([0.0, -1.76])
    dx, dy = (5.83, 7.93) if slider else (5.16, 5.51)
    xy = np.stack([dx * np.cos(a), dy * np.sin(a)], axis=-1)
    if slider:
        xy *= 1.18 - 0.18 * np.abs(np.cos(2.0 * a))[:, None]
    ring = r[:, None, None] * xy[None, :, :]
    ring = np.concatenate(
        [ring, np.broadcast_to(depth[:, None, None], (*ring.shape[:2], 1))], axis=2
    )
    v = np.vstack([ring.reshape(-1, 3), [0.0, 0.0, depth[-1] - 0.17]])
    v[:, 2] += tilt * v[:, 1]
    v += center
    idx = np.arange(len(r) * n).reshape(-1, n)
    g = np.c_[idx, idx[:, 0]].ravel()[grid(len(r), n)]
    cap = np.c_[idx[-1], np.full(n, len(v) - 1), np.roll(idx[-1], -1)]
    f = np.vstack([g, cap])
    uv = ((v[:, :2] - center[:2]) * [2.13, -2.13] + [1922.0 if slider else 1877.0, 909.0]) / [
        2048.0,
        1024.0,
    ]
    return v, f, uv, *jacket.trunk(v)


def pull():
    xy = np.array(
        [
            [-2.0, 1.0],
            [2.1, 1.0],
            [4.11, -1.91],
            [4.64, -16.2],
            [2.61, -19.37],
            [-2.54, -19.37],
            [-4.6, -16.21],
            [-4.0, -1.96],
        ]
    )
    rings = []
    for r, z in [(1.0, -0.13), (0.91, -1.73), (0.57, -1.53), (0.53, -0.09)]:
        arc = xy * [r, 0.71 + 0.29 * r] + [0.0, -3.1 * (1.0 - r)]
        arc[:, 0] += 0.08 * arc[:, 1]
        rings.append(np.c_[arc, z - 0.901 - 0.047 * arc[:, 1]])
    v = np.vstack(rings)
    idx = np.arange(len(v)).reshape(4, 8)
    idx = np.vstack([idx, idx[0]])
    v = v[np.c_[idx, idx[:, 0]]]
    uv = stitch.island(v, 1959.0, 2036.0, 882.0, 946.0)
    f = grid(5, 8)
    v = v.reshape(-1, 3)
    v += [0.21, 1274.31, -131.54]
    return v, f, uv, *jacket.trunk(v)
