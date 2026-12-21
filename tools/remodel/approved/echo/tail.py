"""A rounded hair tie, a curved central fall and loose tapering tresses."""

import numpy as np
from meshutil import vertex_normals
from pupils.shape import bvh, delivered, ease, normal, self_hits, unit
from scipy.interpolate import CubicSpline
from wraith import locks
from wraith.linen import grid

from .coif import HINGE

# x y z, half width and thickness. First opening rests on the tie.
PATH = np.array(
    [
        [0, 39, 128.9, 11.55, 11.55],
        [0, 37, 137, 12.1, 11.61],
        [-0.68, 31, 146, 14.13, 11.63],
        [-1.51, 21, 152, 16.84, 12.46],
        [-2.47, 3, 157, 20.71, 13.34],
        [-1.16, -16, 160.3, 23.85, 13.73],
        [1.06, -43, 166.4, 25.21, 14.31],
        [2.43, -68, 172.9, 28.91, 14.75],
        [2.68, -91, 178.6, 30.17, 15.66],
        [0.34, -117, 183.7, 30.0, 16.07],
        [-1.7, -139, 187.2, 31.44, 16.71],
        [-2.74, -159, 188.5, 30.21, 17.43],
        [0.13, -181, 189.2, 26.3, 16.1],
        [1.71, -197, 189.4, 23.41, 13.36],
        [2.53, -212, 187.6, 17.6, 10.4],
        [1.83, -230, 185.3, 11.17, 7.09],
        [-1.07, -246, 182.2, 1.42, 1.37],
    ],
    float,
)
LAYERS = [(14, 13, 4, 5.63), (10, 12, 4, 3.68), (24, 11, 3, 0.55)]


def course():
    d = np.linalg.norm(np.diff(PATH[:, :3], axis=0), axis=1)
    knots = np.r_[0.0, d.cumsum()]
    return knots, CubicSpline(knots, PATH, bc_type="natural")


def trace(dist, curve):
    end = curve.x[-1]
    s = np.minimum(end, dist)
    p = curve(s)
    tail = np.maximum(dist - end, 0.0)
    p[:, :3] += tail[:, None] * [-0.06, -0.99, -0.14]
    p[:, 2] += 12.1 * ease((dist - 117.0) / 181.0) + 4.36 * ease((dist - 258.0) / 73.0)
    axis = unit(curve(s, 1)[:, :3])
    axis[:, 0] = 0.0
    axis = unit(axis)
    axis[dist < 0.001] = [0.0, 0.0, 1.0]
    side = np.broadcast_to(np.array([1.0, 0.0, 0.0]), axis.shape)
    normal = np.cross(axis, side)
    return p[:, :3], p[:, 3], p[:, 4], side, normal


def roll(d, phi):
    rise = ease((d - 4.0) / 51.0)
    return rise * (
        0.039 * np.sin(0.069 * d + 2.9)
        + 0.069 * np.sin(5.0 * phi + 0.039 * d)
        + 0.051 * np.cos(7.0 * phi - 0.021 * d)
    )


def core():
    d, c = course()
    q, w, h, u, v = trace(d, c)
    phi = np.arange(17) * np.pi / 8.0
    wave = roll(d[:, None], phi)
    x = (1.0 + wave) * np.cos(phi)
    y = (1.0 + wave) * np.sin(phi)
    rings = (
        q[:, None, :]
        + (w[:, None] * u)[:, None, :] * x[..., None]
        + (h[:, None] * v)[:, None, :] * y[..., None]
    )
    rings[:, -1] = rings[:, 0]
    # Drop the duplicated seam before contact tests; split it again for the atlas.
    vertices = rings[:, :16].reshape(-1, 3)
    f = locks.tube(len(d), 16)
    if (
        np.mean(np.sum(normal(vertices, f) * (vertices[f].mean(1) - q[f[:, 0] // 16]), axis=1))
        < 0.0
    ):
        f = f[:, ::-1]
    return delivered(vertices), f


def rail(angle, layer, rng, trial):
    _count, n, m, girth = LAYERS[layer]
    _knots, curve = course()
    phase = rng.uniform(-3.14, 3.14)
    phi = angle + rng.uniform(-0.025, 0.025) + trial * rng.uniform(-0.029, 0.029)
    length = rng.uniform(317.0, 389.0) + 12.0 * np.cos(2.0 * angle + 3.14)
    if layer > 0 and rng.random() < 0.34:
        length *= rng.uniform(0.5, 0.87)
    start = 10.0 + layer * 5.0 + rng.uniform(0.0, 7.0)
    if trial > 3 or layer == 2:
        start += rng.uniform(0.0, 69.0)
    end = np.linspace(0.0, 1.0, n)
    d = start + end**1.26 * (length - start)
    q, w, h, u, v = trace(d, curve)
    # Angular drift is slow near the elastic; the last few centimetres
    # separate into uneven, tapered pieces.
    t = ease((d - 9.0) / 64.0)
    phi += 0.085 * np.sin(d * 0.027 - 0.66) * t
    phi += 0.107 * np.cos(d * 0.047 + phase) * t
    phi += rng.uniform(-0.27, 0.27) * ease((end - 0.47) / 0.52)
    size = girth * rng.uniform(0.72, 1.03)
    radius = size * (0.067 + 0.93 * ease(end / 0.38)) * (1.0 - 0.961 * end**4.7)
    radius = np.maximum(radius, 0.052)
    radius[0] = min(radius[0], 0.21)
    depth = np.maximum(0.033, radius * rng.uniform(0.39, 0.63))
    blade = (
        np.maximum(w, 1.0) + (0.7 + 0.35 * np.cos(3.0 * angle)) * ease((d - 216.0) / 73.0) * 18.0
    )
    free = blade * (1.0 - 0.58 * ease((d - 286.0) / 97.0))
    h = h + 9.91 * ease((d - 223.0) / 72.0)
    ripple = (0.34 + layer * 0.84) * np.sin(0.068 * d + phase)
    pull = 1.02 + layer * 3.7 + rng.uniform(0.56, 3.7) + ripple
    pull += ease((end - 0.27) / 0.45) * rng.uniform(-0.6, 3.8 + layer * 2.6)
    push = depth + pull * ease(end / 0.23)
    push[0] = depth[0] + 0.31 + (rng.uniform(0.67, 4.9) if layer > 0 and trial > 4 else 0.0)
    extra = roll(d, phi)
    guide = q + u * ((free * (1.0 + extra) + push) * np.cos(phi))[:, None]
    guide += v * ((h * (1.0 + extra) + push) * np.sin(phi))[:, None]
    radial = unit(u * np.cos(phi[:, None]) + v * np.sin(phi[:, None]))
    r, s = locks.frame(guide, radial, 0.34 * np.sin(d * 0.026 + phase))
    a = np.arange(m) * np.pi * 2.0 / m
    rings = guide[:, None, :] + (r * radius[:, None])[:, None, :] * np.cos(a)[None, :, None]
    rings += (s * depth[:, None])[:, None, :] * np.sin(a)[None, :, None]
    return delivered(rings.reshape(-1, 3)), locks.tube(n, m)


def tresses():
    base = core()
    rng = np.random.default_rng(361333)
    blocks = [bvh(*base)]
    out = [base]
    for layer, (count, n, m, _) in enumerate(LAYERS):
        vs = []
        fs = []
        order = np.r_[np.arange(count), rng.permutation(count), rng.permutation(count)]
        if layer != 1:
            order = np.r_[
                order, rng.permutation(count), rng.permutation(count), rng.permutation(count)
            ]
        if layer == 2:
            order = np.tile(order, 3)
        for i in order:
            if len(vs) == count:
                break
            angle = 2.0 * np.pi * (i + 0.36 + 0.43 * layer) / count
            for trial in range(23):
                q, f = rail(angle, layer, rng, trial)
                if np.min(np.linalg.norm(q - HINGE, axis=1)) < 20.0:
                    continue
                tree = bvh(q, f)
                margin = locks.clearance(q, f, m)
                if any(b.overlap(tree) or b.overlap(margin) for b in blocks):
                    continue
                if np.min((normal(q, f) * unit(vertex_normals(q, f)[f].mean(1))).sum(1)) < 0.18:
                    continue
                if len(self_hits(q, f)):
                    continue
                fs.append(f + sum(map(len, vs)))
                vs.append(q)
                blocks.append(tree)
                break
        if len(vs) != count:
            raise ValueError(("fall", layer, len(vs)))
        out.append((np.vstack(vs), np.vstack(fs)))
    return out


def lean():
    c, s = np.cos(-0.133), np.sin(-0.133)
    return np.array([[1.0, 0.0, 0.0], [0.0, c, -s], [0.0, s, c]])


def shape(v, seated):
    if not seated:
        return v
    return HINGE + (v - HINGE) @ lean().T


def finish(parts, seated):
    q, f = parts[0]
    n = vertex_normals(q, f)
    # Continuous lighting on the long seam. Put that seam on the
    # underside of the tail, against the girl's back.
    m = len(PATH)
    i, j = np.mgrid[:m, :17]
    k = i * 16 + (j + 12) % 16
    u, v = np.meshgrid(np.linspace(0.111, 0.857, m), np.linspace(0.153, 0.713, 17), indexing="ij")
    uv = np.c_[u.ravel(), v.ravel()]
    p = q[k.ravel()]
    tris = grid(m, 16)
    if np.mean(np.sum(normal(p, tris) * n[k.ravel()[tris]].mean(1), axis=1)) < 0.0:
        tris = tris[:, ::-1]
    # The elastic rests on a concave button, concentric with the
    # end of the stationary knot. Seal the distal tip independently.
    vs = [p]
    fs = [tris]
    ns = [n[k.ravel()]]
    us = [uv]
    for edge, center in [
        (k[0, :-1], HINGE + [0.0, 0.0, 19.86]),
        (k[-1, :-1], q[k[-1, :-1]].mean(0) + [-0.14, -1.1, -0.15]),
    ]:
        pts = np.vstack([q[edge], center])
        g = np.c_[np.arange(16), np.roll(np.arange(16), -1), np.full(16, 16)]
        if (g[0, 1] == 1) and ((edge[0] < 16) == (normal(pts, g)[:, 2].mean() > 0.0)):
            g = g[:, ::-1]
        if edge[0] >= 16 and normal(pts, g)[:, 1].mean() > 0.0:
            g = g[:, ::-1]
        a = np.arange(16) * np.pi / 8.0
        us.append(
            np.vstack([np.c_[0.49 + 0.19 * np.cos(a), 0.825 + 0.009 * np.sin(a)], [0.49, 0.825]])
        )
        ns.append(vertex_normals(pts, g))
        fs.append(g + sum(map(len, vs)))
        vs.append(pts)
    for layer, (q, f) in enumerate(parts[1:]):
        count, length, sides, _ = LAYERS[layer]
        i, j, k = np.mgrid[:count, :length, :sides]
        t = j / (length - 1.0)
        u = 0.027 + t * (0.86 + 0.069 * np.sin(i * 3.71))
        v = 306.0 + 12.0 * ((i + 2 * layer) % 7) + 4.0 * np.cos(k * 2.0 * np.pi / sides)
        us.append(np.stack([u, v / 384.0], axis=-1).reshape(-1, 2))
        ns.append(vertex_normals(q, f))
        fs.append(f + sum(map(len, vs)))
        vs.append(q)
    positions = np.vstack(vs)
    normals = np.vstack(ns)
    if seated:
        normals = normals @ lean().T
    return shape(positions, seated), np.vstack(fs), np.vstack(us), unit(normals)
