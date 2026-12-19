"""Separate coat facings, patch pockets, tie and two breaks in the left sleeve."""

import numpy as np
from pupils.shape import bell, ease
from wraith import stitch, tear
from wraith.linen import grid

from . import jacket


def fray(sleeve):
    i = np.arange(len(sleeve[0]))
    x = (i % 37 + 18) % 36 - 18.0
    y = i // 37
    # A long broken seam over the shoulder. The torn outer cuff
    # of the elbow opens diagonally into an irregular diamond.
    start = 2.82 + 0.59 * np.sin(x * 2.1 + 0.73) + 0.37 * bell(x, 2.0, 1.91)
    finish = 4.37 + 0.28 * np.sin(x * 1.2 - 0.11) - 0.023 * x * x + 0.69 * bell(x, -2.51, 1.23)
    seam = np.maximum.reduce([start - y, y - finish, -4.67 - x, x - 4.36])
    top = 14.3 + 0.73 * x + 0.74 * np.sin(x * 1.1)
    lower = 17.81 + 0.69 * x - 0.12 * (x - 0.55) ** 2
    elbow = np.maximum.reduce([top - y, y - lower, -2.36 - x, x - 3.28])
    return tear.cut(sleeve, True, np.minimum(seam, elbow), True)


def details(items):
    items[2], marks, rim = fray(items[2])
    items += (
        [pocket(items[0], s) for s in (1, -1)]
        + [cuff(items[i], s) for i, s in [(1, 1), (2, -1)]]
        + [facing(items[0], s) for s in (1, -1)]
        + [tie()]
    )
    return marks, rim


def pocket(coat, side):
    from scipy.ndimage import map_coordinates

    shell = coat[0].reshape(-1, 69, 3)
    a = np.array([0.0, 0.084, 0.23, 0.41, 0.61, 0.81, 0.923, 1.0])[None, :]
    u = np.array([0.0, 0.033, 0.181, 0.236, 0.38, 0.62, 0.87, 1.0])[:, None]
    i = 25.17 + u * 8.78 + a * 0.77 + 1.31 * bell(a, 0.38, 0.36) * (1.0 - u) ** 2
    i += 0.57 * side * a + 0.41 * np.sin(a * 3.31 + side) * u
    c = 3.11 + a * 8.65 - 0.19 * side + 0.27 * np.sin(u * 2.71)
    col = c if side > 0 else 68.0 - c
    q = np.stack(
        [map_coordinates(axis, (i, col), order=1) for axis in shell.transpose(2, 0, 1)], axis=2
    )
    arc = c * np.pi / 34.0
    bulge = 5.52 + 7.57 * bell(u, 0.103, 0.162) + 7.31 * np.sin(a * np.pi) * bell(u, 0.38, 0.46)
    bulge -= 4.41 * bell(u, 0.24, 0.046) * bell(a, 0.46, 0.48)
    q[:, :, 0] += side * bulge * np.sin(arc)
    q[:, :, 2] -= bulge * np.cos(arc)
    v = q.reshape(-1, 3)
    l = 1660.0 if side == 1 else 1783.0
    return v, grid(8, 7)[:, ::-side], stitch.island(q, l, l + 111.0, 865.0, 958.0), *jacket.trunk(v)


def cuff(item, side):
    end = item[0][29 * 37 : 30 * 37 : 2]
    center = end[:-1].mean(0)
    u = np.array([0.0, 0.39, 1.0])[:, None]
    a = np.linspace(0.0, 2.0 * np.pi, 19)[None, :]
    q = end + (end - center) * (u * 0.228 - 0.125)[..., None]
    x, y, z = q.transpose(2, 0, 1)
    x += side * (u * (1.48 + 1.41 * np.cos(5.0 * a)))
    z += u * (2.61 * np.sin(a) + 0.87 * np.sin(3.0 * a) - 1.09)
    y += u * (-37.81 - 2.96 * np.sin(2.0 * a - 0.52 * side)) - 2.0
    q[:, -1] = q[:, 0]
    l = 1656.0 if side == 1 else 1853.0
    v = q.reshape(-1, 3)
    j = np.broadcast_to([7 if side > 0 else 16, 0, 0, 0], (len(v), 4))
    w = np.broadcast_to([1.0, 0.0, 0.0, 0.0], j.shape)
    return v, grid(3, 18)[:, ::-side], stitch.island(q, l, l + 183.0, 971.0, 1017.0), j, w


def facing(coat, side):
    from scipy.ndimage import map_coordinates

    shell = coat[0].reshape(-1, 69, 3)
    u = np.array([0.0, 0.33, 0.86, 1.0])[None, :]
    h = np.arange(2.0, 17.0)[:, None]
    span = np.interp(
        h.ravel(),
        [2.0, 4.0, 6.0, 8.0, 10.0, 13.0, 15.0, 16.0],
        [1.1, 2.41, 3.21, 2.66, 2.63, 2.31, 1.11, 0.19],
    )[:, None]
    a = 0.23 + u * span
    band = bell(h, 15.6, 2.16)
    i = h + (0.33 * bell(h, 4.0, 0.8) - 0.44 * bell(h, 6.0, 0.7)) * u
    i += 0.68 * u * bell(h, 2.0, 2.0)
    col = a if side == 1 else 68.0 - a
    q = np.stack(
        [map_coordinates(axis, (i, col), order=1) for axis in shell.transpose(2, 0, 1)], axis=2
    )
    z = 4.1 + (1.0 - band) * (2.91 * np.sin(2.9 * u) + 5.16 * bell(u, 0.88, 0.51))
    q[:, :, 2] -= z
    q[:, :, 0] += side * (0.47 * z + u * 1.81)
    v = q.reshape(-1, 3)
    l = 206.0 if side == 1 else 780.0
    return (
        v,
        grid(len(q), 3)[:, ::-side],
        stitch.island(q, l, l + 108.0, 160.0, 329.0),
        *jacket.trunk(v),
    )


def tie():
    # Fold the knot over the tongue and let the fabric disappear
    # into the point of the opening above the first button.
    rows = np.array(
        [
            [1432.0, -124.0, 7.1, 2.1],
            [1427.0, -134.0, 10.8, 5.1],
            [1421.0, -143.0, 16.37, 8.96],
            [1408.0, -150.0, 15.4, 8.1],
            [1396.0, -150.0, 12.9, 6.7],
            [1393.0, -148.0, 11.4, 5.7],
            [1392.0, -143.5, 10.44, 3.4],
            [1387.0, -143.8, 12.8, 3.1],
            [1376.0, -143.1, 15.3, 2.1],
            [1356.0, -141.7, 18.9, 1.4],
            [1336.0, -140.7, 19.6, 1.8],
            [1317.0, -139.1, 14.8, 2.4],
            [1290.0, -136.7, 8.22, 1.8],
            [1261.0, -136.3, 1.4, 0.41],
        ]
    )
    y, z, w, l = rows.T[:, :, None]
    u = np.array([-1.0, -0.87, -0.53, 0.0, 0.48, 0.85, 1.0])[None, :]
    b = bell(y, 1386.0, 20.0)
    x = u * w + 1.37 * np.sin((y - 1327.0) * 0.039) * ease((y - 1261.0) / 44.0)
    d = z + l * (0.71 * u**2 + 0.29 * u**6) + b * bell(u, -0.064, 0.34) * 2.0
    h = y - u * 1.94 * ease((y - 1383.0) / 16.0)
    q = np.stack([x, h, d], axis=2)
    v = q.reshape(-1, 3)
    return (
        v,
        grid(len(rows), len(u[0]) - 1)[:, ::-1],
        stitch.island(q, 1907.0, 2038.0, 863.0, 957.0),
        *jacket.trunk(v),
    )


# The atlas openings under both armholes have enough room for two finishes.
CENTERS = ((261.0, 368.0), (834.0, 368.0))
RADIUS = 23.0


def fasten(a, coat):
    from hollow import buttons
    from hollow.glaze import material

    pieces = []
    for i, (x, y) in enumerate([(2.4, 1231.0), (1.4, 1143.0), (0.83, 1054.0), (3.14, 945.0)]):
        v, t, uv, _, _ = buttons.stud(
            coat, np.array([x, y, 0.0]), [0.0, 1.0, 0.0], [0.0, 0.0, -1.0], 10.86, 24, 0.731 * i, 0
        )
        size = np.array([2048.0, 1024.0])
        st = (uv * size - buttons.HORN[0]) / buttons.RADIUS
        uv = (CENTERS[i % 2] + st * RADIUS) / size
        pieces.append((v, t, uv, *jacket.trunk(np.tile(v[-1], (len(v), 1)))))
    stitch.join(a.parts[2], pieces)
    material(a, 2).update(
        baseColorTexture={"index": 4}, baseColorFactor=[1.0, 1.0, 1.0, 1.0], roughnessFactor=0.536
    )


def anchors(a, items, sel, rim):
    from wraith import warp

    offsets = np.cumsum([0] + [len(item[0]) for item in items])
    v = items[2][0][rim]
    pins = rim + offsets[2]
    edges = [pins[v[:, 1] > 1215.0], pins[v[:, 1] <= 1215.0], offsets[2] + 26 * 37 + np.arange(36)]
    ids = [np.searchsorted(sel, e) for e in edges]
    if any(np.any(sel[idx] != e) for idx, e in zip(ids, edges)):
        raise ValueError("X04 unused thread anchor")
    return warp.motion(a, ids, edges, (0, 2, 3, 4))


def inset(rgb):
    for i, (cx, cy) in enumerate(CENTERS):
        y, x = np.mgrid[-27:27, -27:27] + 0.5
        r = np.hypot(x, y)
        phi = np.arctan2(y, x)
        bore = np.hypot(abs(x) - 4.7, abs(y) - 4.7)
        bevel = bell(r, 17.6, 1.52)
        inset = bell(r, 15.0, 1.43)
        fleck = np.sin(1.41 * r + 0.87 * np.cos(5.0 * phi)) + 0.7 * np.sin(x * 1.1 + y * 0.49)
        thread = bell(abs(y + 0.13 * x) - 4.7, 0.0, 1.18) * np.exp(-((x / 5.21) ** 8))
        val = 35.7 + 2.62 * fleck + 19.9 * bevel - 15.9 * inset
        val -= 33.0 * np.exp(-((bore / 2.64) ** 4))
        val += 28.61 * thread + 7.12 * np.sin(phi + i * 1.37) * bevel - 3.1 * i
        rgb[int(cy) - 27 : int(cy) + 27, int(cx) - 27 : int(cx) + 27] = np.maximum(
            4.0, val[..., None]
        ) + [3.5, 1.21, 0.51]
