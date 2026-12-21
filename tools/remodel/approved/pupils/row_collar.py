"""Re-cut the boy's inner shirt, double lapel and piped edge after posing.

Keep the neck and jacket seams shared. Give the folded facing a regular
two-sided grid, so decimation cannot collapse its thin return or UV islands.
"""

from io import BytesIO

import numpy as np
from finish_mesh import bell, ease, unit
from meshutil import vertex_normals, weld
from PIL import Image
from scipy.ndimage import distance_transform_edt, map_coordinates
from scipy.spatial import cKDTree

from .parts import piece
from .pattern import pattern
from .row_pose import Part
from .row_trim import bridge, corner, quads, rim
from .shape import improve
from .tone import mottle


def phi(q):
    return np.arctan2(q[:, 0], -q[:, 2] - 107.0)


def loops(a, b):
    a = np.roll(a, -np.argmin(phi(a)), axis=0)
    b = np.roll(b, -np.argmin(phi(b)), axis=0)
    x, y = phi(a), phi(b)
    where = np.argmin(abs(np.exp(1j * y) - np.exp(1j * x[0])))
    y = np.unwrap(np.roll(y, -where))
    y += np.rint((x[0] - y[0]) / (2 * np.pi)) * 2 * np.pi
    b = np.roll(b, -where, axis=0)
    if min(np.diff(x).min(), np.diff(y).min()) <= 0:
        raise ValueError("Folded neckline")
    return a, b, x, y


def lower_neck(s):
    """A shallow V across the front. Keep the back of the neck under the facing."""
    v, t, b = weld(s.v, s.t, 0.001)
    a = rim(s)[0]
    angle = phi(a)
    y = 1094.8 + 19.79 * (1.0 - np.cos(angle)) + 1.5 * np.sin(1.6 * angle + 0.26)
    y -= 12.8 * bell(angle, 0.03, 0.52)
    x = v.copy()
    move = (y - a[:, 1]) * ease((1.21 - np.abs(angle)) / 0.48)
    theta = phi(v)
    low = np.interp(theta, angle, a[:, 1], period=2 * np.pi)
    step = np.interp(theta, angle, move, period=2 * np.pi)
    along = ease(1.0 - (v[:, 1] - low) / 67.0) * ease((v[:, 2] + 187.0) / 20.0)
    orig = (
        (22.0 + 5.0 * bell(abs(v[:, 0]), 35.0, 15.0))
        * ease((1148.0 - v[:, 1]) / 66.0)
        * ease((v[:, 2] + 192.0) / 21.0)
    )
    x[:, 1] += step * along + orig * (1.0 - ease((1.21 - np.abs(theta)) / 0.48))
    s.normals = unit(s.normals + (vertex_normals(x, t) - vertex_normals(v, t))[b])
    s.v = x[b]


def jersey(head, coat):
    outer, inner, x, y = loops(rim(coat)[0], rim(head)[0][::-1])
    inner0 = np.array([np.interp(x, y, c, period=2 * np.pi) for c in inner.T]).T
    middle = outer * 0.478 + inner0 * 0.522
    middle[:, 1] += 0.35
    v = np.vstack((outer, middle, inner))
    m = len(x)
    i = np.arange(m)
    f = bridge(i, i + m, x, x) + bridge(i + m, np.arange(len(y)) + 2 * m, x, y)
    t = np.array(f)
    n = unit(vertex_normals(v, t))
    sizes = [m, m, len(y)]
    # Unroll a narrow cotton band into a free square of the boy's atlas.
    shade = np.repeat([0.39, 0.91, 0.66], sizes)
    shade *= (
        1.0
        - 0.35 * ease((v[:, 2] + 171.0) / 45.0)
        + 0.038 * np.sin(v[:, 0] * 0.53 + v[:, 1] * 0.27)
    )
    angle = phi(v)
    rr = np.repeat([84.0, 71.0, 59.0], sizes)
    uv = 0.5 + np.c_[np.sin(angle), np.cos(angle)] * rr[:, None] / 184
    z, x = np.indices((184, 184)) + 0.5 - 92.0
    r = np.hypot(x, z)
    alpha = np.arctan2(x, z)
    fine, mid, blot = mottle(x, np.zeros_like(x), z)
    draw = r - 0.33 * mid - 0.48 * blot
    grey = 146.0 + 10.7 * fine + 5.7 * mid + 5.9 * blot + 5.4 * np.sin(158.0 * alpha + draw * 0.05)
    grey -= 36.0 * bell(draw, 69.0, 0.93) + 14.0 * bell(draw, 67.1, 2.1)
    grey += 17.0 * bell(draw, 71.0, 1.0)
    grey -= 25.0 * bell(draw, 59.0, 1.7)
    tile = Image.fromarray(np.clip(grey[..., None] + [0.0, 0.1, -2.0], 0.0, 255.0).astype(np.uint8))
    return Part(coat.mat, v, t, n, uv, shade, tile)


def roll(coat, q):
    delta = q - [0.0, 0.0, -107.0]
    delta[:, 1] = 0
    v = rim(coat)[0]
    ring = np.concatenate(
        [a * v + (1.0 - a) * np.roll(v, -1, axis=0) for a in np.linspace(0, 1, 12)]
    )
    d = cKDTree(ring).query(q)[0]
    influence = ease((126.0 - d) / 119.0)
    return q + influence[:, None] * (unit(delta) * 1.52 + [0.0, 5.86, 0.0])


def drape(actor, coat, s):
    # Recover (side, depth, arc) on the unposed topology. All UV splits
    # share the same displacement and correction to their authored normals.
    _, v, t, _, b = piece(actor, "R05_casualsuit", 2016)
    ix = pattern(v, t)
    grid = np.zeros((len(v), 3), int)
    grid[ix] = np.indices(ix.shape).transpose(1, 2, 3, 0)
    tu = grid[b]
    q = roll(coat, s.v)
    x, y, z = q.T
    strength = 0.642 * ease((tu[:, 1] - 6.0) / 7.0)
    front = ease((-z - 72.0) / 97.0)
    back = ease((z + 85.0) / 58.0)
    dx = -5.7 * np.tanh(x * 0.023)
    dy = -12.1 + 9.3 * front
    dz = 12.5 * front - 7.0 * back
    dv = np.c_[dx, dy, dz] * strength[:, None]
    v, f, m = weld(s.v, s.t, 0.001)
    r = q + dv
    Q = np.zeros_like(v)
    Q[m] = r
    n = unit(s.normals + (vertex_normals(Q, f) - vertex_normals(v, f))[m])
    return Part(s.mat, r, s.t, n, s.uv), tu


def grid_faces(g):
    sheets = []
    for v in [g[0], g[1], g[:, 0], g[:, -1], g[:, :, 0], g[:, :, -1]]:
        a = v[:-1, :-1].ravel()
        b = v[:-1, 1:].ravel()
        c = v[1:, 1:].ravel()
        d = v[1:, :-1].ravel()
        sheets.append(np.r_[np.c_[a, b, c], np.c_[a, c, d]])
    return sheets


def cape(s, tu):
    rows = [0, 2, 3, 5, 6, 7, 9, 11, 13]
    src = np.zeros((2, 14, 72, 3))
    src[tuple(tu.T)] = s.v
    normal = np.zeros_like(src)
    normal[tuple(tu.T)] = s.normals
    x = src[:, rows]
    col = corner(x.transpose(2, 0, 1, 3).reshape(72, -1), 43)
    v = x[:, :, col].reshape(-1, 3)
    n = normal[:, rows][:, :, col].reshape(-1, 3)
    p = np.arange(len(v)).reshape(2, len(rows), len(col))
    f = grid_faces(p)
    for i, row in enumerate(f):
        u, z, b = v[row].transpose(1, 0, 2)
        if (np.cross(z - u, b - u) * n[row].mean(1)).sum() < 0:
            f[i] = row[:, ::-1]
    t = np.vstack(f)
    q = improve(v, t, v.copy(), 0.53)
    n = unit(n + vertex_normals(q, t) - vertex_normals(v, t))
    return Part(s.mat, q, t, n, np.empty((len(q), 2))), rows, col


def patchcord(s, p, r, c):
    """Re-anchor both narrow cords to the return at every retained turn."""
    g = p.v.reshape(2, len(r), len(c), 3)[0]
    end = g[-1]
    prev = end + (g[-2] - end) / (r[-1] - r[-2])
    facing = unit(np.cross(np.gradient(0.6 * end + 0.4 * prev, axis=0), end - prev))
    if facing[len(c) // 2, 2] < 0:
        facing *= -1.0
    path = np.stack([end + 0.55 * unit(end - prev), 0.6 * end + 0.4 * prev + 0.26 * facing])
    v = s.v.reshape(2, 72, 6, 3)[:, c]
    j = np.arange(2 * 72 * 6).reshape(2, 72, 6)[:, c][:, :, [0, 2, 4]]
    pos = s.v[j] - v.mean(2, keepdims=True) + path[:, :, None]
    k = np.arange(j.size).reshape(j.shape)
    return Part(
        s.mat, pos.reshape(-1, 3), quads(k), s.normals[j].reshape(-1, 3), s.uv[j].reshape(-1, 2)
    )


def dye(actor, s, p, r, c, tu):
    """Resample the fully unfolded UVs once, with padding at both ends."""

    from boy.raster import zbuffer

    def uv(grid):
        layer, band, station = grid.T
        x = 4 + np.where(layer == 0, band, 27 - band) * (183.0 / 27.0)
        y = 4 + station * (806.0 / 71.0)
        return np.c_[x, y]

    at = uv(tu)
    _, f, w = zbuffer(at, np.zeros(len(at)), s.t, (816, 192))
    use = f >= 0
    coords = (s.uv[s.t[f[use]]] * w[use, :, None]).sum(1)
    ix = actor.source(actor.by_name(s.mat))
    source = np.asarray(Image.open(BytesIO(actor.g.image_bytes(ix))).convert("RGB"))
    canvas = np.zeros((816, 192, 3), np.uint8)
    for k in range(3):
        canvas[:, :, k][use] = map_coordinates(
            source[:, :, k],
            coords.T[::-1] * np.array(source.shape[:2])[:, None] - 0.5,
            order=1,
            mode="nearest",
        )
    a, b, c0 = np.meshgrid([0, 1], r, c, indexing="ij")
    p.uv = uv(np.stack([a, b, c0], -1).reshape(-1, 3)) / np.array([192.0, 816.0])
    extend = distance_transform_edt(~use, return_distances=False, return_indices=True)
    canvas = canvas[tuple(extend)]
    p.tile = Image.fromarray(canvas)


def tailor(actor, src, out):
    lower_neck(out["head"])
    out["polo"] = jersey(out["head"], out["coat"])
    dense, tu = drape(actor, src["coat"], src["lapel"])
    lapel, rows, col = cape(dense, tu)
    dye(actor, dense, lapel, rows, col, tu)
    out["lapel"] = lapel
    out["cord"] = patchcord(src["cord"], lapel, rows, col)
