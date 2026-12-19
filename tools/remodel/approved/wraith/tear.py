"""Open the wool along a traced path, turn its rim over a recessed backing."""

import numpy as np
from meshutil import vertex_normals, weld
from pupils.shape import bell, ease

from . import bind


def trace(i, sleeve):
    if sleeve:
        # The tear continues around the atlas cut on the shoulder.
        y = i // 37
        x = ((i % 37 + 16) % 36) - 16.0
        top = 4.7 + 0.19 * x - 1.46 * bell(x, -2.0, 2.9) + 0.47 * np.sin(2.3 * x + 0.72)
        bot = 6.7 + 0.08 * x - 0.037 * x * x + 0.74 * bell(x, -1.0, 2.31) + 0.32 * np.cos(1.74 * x)
        return np.maximum.reduce([top - y, y - bot, (-7.8 - x) * 0.48, (x - 6.91) * 0.62])
    # The lining is visible in a much narrower rip at the left pocket.
    y = i // 69
    x = 68.0 - i % 69
    centre = 10.7 - 0.94 * (y - 29.0) + 0.19 * np.sin(2.8 * y)
    half = 0.54 + 0.59 * bell(y, 30.8, 1.5) + 0.36 * np.cos(2.9 * y)
    return np.maximum.reduce([abs(x - centre) - half, (28.7 - y) * 1.6, (y - 33.32) * 1.7])


def cut(obj, sleeve, line=None, coarse=False):
    v, t, uv, j, w = obj
    u, g, b = weld(v, t, tol=0.0002)
    n = vertex_normals(u, g)[b]
    d = trace(np.arange(len(v)), sleeve) if line is None else line
    inner = d < 0.0
    mixed = inner[t].any(1) & ~inner[t].all(1)
    rim = t[mixed]
    # For each crossed triangle, order edges from unbroken cloth
    # towards the exposed underlay. Share each new point on both faces.
    pairs = np.vstack((rim[:, [0, 1]], rim[:, [1, 2]], rim[:, [2, 0]]))
    pairs = pairs[inner[pairs].sum(1) == 1]
    pairs = np.where(inner[pairs[:, :1]], pairs[:, ::-1], pairs)
    ab = np.unique(pairs, axis=0)
    mapping = {tuple(k): i for i, k in enumerate(ab)}
    a, c = ab.T
    r = (d[a] / (d[a] - d[c])).clip(0.323, 0.677)
    along = np.array([-0.239, -0.137, -0.058, 0.04, 0.145, 0.238])
    if coarse:
        along = np.array([-0.256, -0.092, 0.078, 0.258])
    span = r[:, None] + along
    at = v[a] + r[:, None] * (v[c] - v[a])
    x, y, z = at.T
    phase = 0.52 * x + 0.306 * y - 0.342 * z
    lift = 4.4 + np.sin(phase) * 1.77 + 1.03 * np.sin(2.0 * phase)
    if sleeve:
        lift += bell(x, 232.0, 21.0) * 3.58
    else:
        lift *= 0.79
    profile = np.array([0.0, 0.58, 0.91, 0.89, 0.42, 0.0])
    depth = 5.9 if sleeve else 4.8
    ext = lift[:, None] * profile - depth * np.array([0.0, 0.0, 0.0, 0.0, 0.77, 1.0])

    lip = [0.0, 0.0, 0.0, 0.0, 0.21, 1.0]
    raw = [0.0, 0.17, 0.73, 1.0, 0.48, 0.12]
    point = 3
    if coarse:
        # On the longer rent leave enough points along the outline;
        # the thin knit turns back in four steps instead of six.
        depth = 7.41
        height = 1.37 * lift + 0.68
        ext = height[:, None] * [0.084, 1.0, 0.76, 0.0] - depth * np.array([0.0, 0.0, 0.14, 1.0])
        lip = [0.0, 0.0, 0.16, 1.0]
        raw = [0.0, 0.87, 1.0, 0.097]
        point = 2

    def expand(q):
        return (
            q[a, None, :] * (1.0 - span[:, :, None]) + q[c, None, :] * span[:, :, None]
        ).reshape(-1, q.shape[1])

    points = expand(v) + expand(n) * ext.reshape(-1, 1)
    idx = np.arange(len(points)).reshape(span.shape) + len(v)
    v = v.copy()
    v[inner] -= n[inner] * depth
    strips = []
    for triangle in rim:
        s = inner[triangle]
        k = np.flatnonzero(s != np.median(s))[0]
        p, q, h = np.roll(triangle, -k)
        if inner[p]:
            l = idx[mapping[q, p]][::-1]
            r = idx[mapping[h, p]][::-1]
        else:
            l = idx[mapping[p, q]]
            r = idx[mapping[p, h]]
        l = np.r_[l, q]
        r = np.r_[r, h]
        strips.append([p, l[0], r[0]])
        for k in range(len(l) - 1):
            strips.extend([[l[k], l[k + 1], r[k]], [r[k], l[k + 1], r[k + 1]]])
    t = np.vstack([t[~mixed], strips])
    v = np.vstack([v, points])
    if sleeve:
        assert np.all(j[a] == j[c])
        jj = np.repeat(j[a], len(along), axis=0)
        ww = expand(w)
        j = np.vstack([j, jj])
        w = np.vstack([w, ww])
        v, w = fair(v, t, idx, w)
    else:
        v, _ = fair(v, t, idx)
        jj, ww = bind.trunk(v[-len(points) :])
        j = np.vstack([j, jj])
        w = np.vstack([w, ww])
    lining = np.r_[inner.astype(float), np.tile(lip, len(a))]
    fluff = np.r_[np.zeros(len(inner)), np.tile(raw, len(a))]
    return (v, t, np.vstack([uv, expand(uv)]), j, w), np.c_[lining, fluff], idx[:, point]


def fair(v, t, idx, binding=None):
    from meshutil import adjacency

    u, g, b = weld(v, t, 0.0002)
    if binding is not None:
        first = np.unique(b, return_index=True)[1]
        u = np.c_[u, binding[first]]
    G = adjacency(g, len(u))
    count = np.asarray(G.sum(axis=1)).reshape(-1, 1)
    ids = np.unique(b[idx.ravel()])
    collar = np.setdiff1d(G[ids].nonzero()[1], ids)
    for k in range(7):
        c = (G @ u) / np.maximum(1.0, count)
        u[ids] += 0.27 * (c[ids] - u[ids])
        if binding is not None:
            u[collar] += 0.062 * (c[collar] - u[collar])
    return u[b, :3], u[b, 3:]


def flaps(coat):
    from scipy.ndimage import map_coordinates

    from .linen import grid

    # Worn corners lift off the breast of the pocket just enough to
    # catch a glancing highlight. The torn side is turned further back.
    shell = coat[0][: 65 * 69].reshape(65, 69, 3)
    for side, x0 in [(1, 1847.0), (-1, 1948.0)]:
        s = np.array([0.0, 0.046, 0.126, 0.28, 0.51, 0.75, 0.884, 0.96, 1.0])[None, :]
        u = np.array([0.0, 0.127, 0.48, 0.89, 0.975, 1.0])[:, None]
        depth = np.array([2.8, 4.46, 5.58, 6.38, 6.0, 3.59])[:, None]
        climb = ease((u - 0.58) / 0.42)
        taper = (0.08 + 0.46 * climb) * (s - 0.5)
        col = 11.35 + 7.84 * s - taper
        row = 27.61 + 2.58 * u + 0.67 * s
        row -= climb * 0.26 * (abs(s - 0.5) * 2.0) ** 8
        if side < 0:
            fray = ease((0.38 - s) / 0.37) * ease((u - 0.2) / 0.75)
            col += 0.54 * fray
            row -= 0.38 * fray
            depth = depth + 5.3 * fray
        point = np.stack(
            [
                map_coordinates(axis, (row, col if side == 1 else 68.0 - col), order=1)
                for axis in shell.transpose(2, 0, 1)
            ],
            axis=-1,
        )
        direction = point * [1.0, 0.0, 1.0]
        axis = direction / np.linalg.norm(direction, axis=2, keepdims=True)
        depth = depth - 0.93 * (abs(s - 0.5) * 2.0) ** 14 + 1.12 * np.sin(3.7 * s + side * 0.97) * u
        v = (point + depth[:, :, None] * axis).reshape(-1, 3)
        uv = np.stack(np.meshgrid(x0 + 88.0 * s[0], 904.0 + 77.0 * u[:, 0]), axis=-1).reshape(
            -1, 2
        ) / [2048.0, 1024.0]
        yield v, grid(len(u), 8)[:, ::-side], uv, *bind.trunk(v)
