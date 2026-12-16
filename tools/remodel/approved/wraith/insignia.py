"""Black braid, two captive links, brushed badge and individually seated buttons."""

import numpy as np
from pupils.shape import bell, ease
from scipy.spatial.transform import Rotation

from . import bind
from .linen import grid
from .revers import plain


def braid():
    for side in [1, -1]:
        t = np.array([0.0, 0.061, 0.166, 0.27, 0.43, 0.59, 0.73, 0.84, 0.93, 0.972, 1.0])[:, None]
        u = np.array([-1.0, -0.86, -0.41, 0.42, 0.87, 1.0])[None, :]
        x = 49.0 - 45.05 * t + (0.44 + 1.07 * side) * np.sin(t * np.pi)
        y = 1507.0 - 173.55 * t
        z = -117.0 - 13.0 * ease(t / 0.31) - 31.0 * t
        z -= 7.5 * bell(t, 0.18, 0.137)
        width = 6.2 - 2.69 * ease((t - 0.87) / 0.13)
        angle = 0.36 * (1.0 - t) + 0.14 * np.sin(4.0 * t + side)
        x = x + u * width
        y = y - 0.22 * u * width * ease((1.0 - t) / 0.12)
        z = z + u * width * angle - 0.53 * (1.0 - u * u) + 0.29 * (u**6)
        x += 2.8 * ease((0.43 - t) / 0.43)
        z -= 11.8 * ease((0.29 - t) / 0.29)
        arc = np.stack([x, y, z], axis=-1)
        loop = np.array([[76.0, 1521.0, -73.0], [63.0, 1520.0, -109.0], [56.0, 1519.0, -125.0]])
        loop = loop[:, None, :] + u[..., None] * np.array([3.0, -4.0, 2.68])
        q = np.vstack([loop, arc]) * [side, 1.0, 1.0]
        q = q[:, [0, 1, 2, 4, 5]]
        yield plain(q.reshape(-1, 3), grid(len(q), 4)[:, ::-side])


def rectangle(rx, ry, b):
    return np.array(
        [
            [rx, ry - b],
            [rx - b, ry],
            [-rx + b, ry],
            [-rx, ry - b],
            [-rx, -ry + b],
            [-rx + b, -ry],
            [rx - b, -ry],
            [rx, -ry + b],
        ]
    )


def links():
    # Leave the aperture open for the second loop to turn through it.
    for center, extent, turn in [
        ((0, 1326, -161.7), (9.35, 7.15), 0.0),
        ((0, 1316.2, -162.0), (5.8, 8.24), np.pi * 0.452),
    ]:
        path = np.array(
            [[2.32, 0.51], [2.32, -0.54], [1.3, -1.31], [0.1, -0.75], [0.0, 0.62], [1.3, 1.35]]
        )
        pts = []
        for d, z in path:
            xy = rectangle(extent[0] - d, extent[1] - d, 2.2 - d * 0.3)
            pts.append(np.c_[xy, np.full(8, z)])
        v = np.vstack(pts) @ Rotation.from_euler("Y", turn).as_matrix().T + center
        stride = 9
        f = grid(len(path) + 1, 8)
        f = (f // stride * 8 + f % stride % 8) % len(v)
        yield plain(v, f[:, ::-1])


def card():
    # The narrow bevel surrounds a slightly recessed field.
    # z, inset. Front and rear faces use separate UV space below.
    dims = [
        (1.9, 1.8),
        (1.6, 0.43),
        (0.36, 0.0),
        (-0.98, 0.0),
        (-2.0, 0.56),
        (-2.45, 1.67),
        (-2.14, 2.8),
        (-1.51, 3.67),
        (-1.51, 4.63),
    ]
    pts = []
    maps = []
    for i, (z, d) in enumerate(dims):
        xy = rectangle(24.5 - d, 28.85 - d, 2.82 - 0.29 * d)
        pts.append(np.c_[xy, np.full(8, z)])
        xy = rectangle(63.0 - i * 2.0, 69.0 - i * 2.0, 6.0 - 0.49 * i)
        maps.append([1738.0, 942.0] + xy * [-1.0, -1.0])
    f = grid(len(pts), 8)
    f = f // 9 * 8 + f % 9 % 8
    # Straight bevel, slightly canted with the weight of the lower link.
    pts.extend([pts[0].copy(), pts[-1].copy()])
    maps.append([1822.0, 942.0] + rectangle(12.0, 16.0, 2.0) * [-1.0, -1.0])
    maps.append([1738.0, 942.0] + rectangle(38.0, 44.0, 2.0) * [-1.0, -1.0])
    i = len(dims) * 8
    a = np.arange(1, 7)
    cap = np.c_[a * 0, a, a + 1]
    f = np.vstack([f, cap + i, cap[:, ::-1] + i + 8])
    v = np.vstack(pts) @ Rotation.from_euler("YXZ", [-0.019, 0.008, 0.025]).as_matrix().T + [
        0.37,
        1278.78,
        -162.94,
    ]
    return v, f, np.vstack(maps) / [2048.0, 1024.0], *bind.trunk(v)


def seat(v, f, X, Y, *, support=False):
    # Intersect the negative-Z line with the garment's actual triangles,
    # so that the stud is normal to its own side of a fold.
    tri = v[f]
    keep = ((tri[:, :, :2].min(1) <= [X, Y]) & (tri[:, :, :2].max(1) >= [X, Y])).all(1)
    a, b, c = tri[keep].transpose(1, 0, 2)
    normal = np.cross(b - a, c - a)
    bc = np.stack([(b - a)[:, :2], (c - a)[:, :2]], axis=-1)
    d = np.linalg.solve(bc, ([X, Y] - a[:, :2])[:, :, None])[:, :, 0]
    ids = (d.min(1) >= -1.0e-9) & (d.sum(1) <= 1.0 + 1.0e-9)
    points = a + (b - a) * d[:, :1] + (c - a) * d[:, 1:]
    i = np.argmin(np.where(ids, points[:, 2], np.inf))
    assert ids[i]
    n = normal[i] / np.linalg.norm(normal[i])
    if n[2] > 0.0:
        n = -n
    if support:
        return points[i], f[keep][i], np.r_[1.0 - d[i].sum(), d[i]]
    return points[i], n


def button(cloth, x, y, r, count):
    a, n = seat(*cloth[:2], x, y)
    i = np.cross([0.0, 1.0, 0.0], n)
    i /= np.linalg.norm(i)
    j = np.cross(n, i)
    angle = np.arange(count) * 2.0 * np.pi / count
    radial = np.outer(np.cos(angle), i) + np.outer(np.sin(angle), j)
    # A slightly concave horn rim with a low shank behind it.
    rings = [(0.58, 0.15), (0.98, 0.33), (0.91, 0.61)]
    v = np.vstack([a + r * (h * n + s * radial) for s, h in rings] + [a + 0.47 * r * n])
    k = np.arange(count)
    f = grid(3, count)
    f = f // (count + 1) * count + f % (count + 1) % count
    return plain(v, np.vstack([f[:, ::-1], np.c_[k, (k + 1) % count, k * 0 + count] + 2 * count]))


def fasteners(coat, shirt):
    for x, y in [(126.0, 1360.0), (113.0, 1232.0), (113.0, 1092.0)]:
        for side in (-1, 1):
            yield button(coat, x * side, y, 10.6, 8)
    for y in [1494.0, 1429.0, 1366.0, 1184.0]:
        yield button(shirt, 0.0, y, 6.12, 6)
