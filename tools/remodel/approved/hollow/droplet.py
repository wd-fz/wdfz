"""Wet ridges on the split cheek and a hanging bead at the low side of the lip."""

import numpy as np
from meshutil import vertex_normals
from pupils.shape import bvh, delivered, ease, normal, self_hits, unit

from .craquelure import TRACKS, guide_xy


def tear(skin):
    # Down is expressed in the bind frame of the pitched, tilted head.
    # Round both ends instead of leaving a transparent plane at grazing angles.
    down = unit(np.array([0.209, -0.944, -0.262]))
    wide = unit(np.cross(down, [0.0, 0.0, -1.0]))
    depth = np.cross(down, wide)
    profile = np.array(
        [
            [0.10, 0.43],
            [0.31, 0.91],
            [0.73, 1.24],
            [1.26, 1.37],
            [1.83, 1.19],
            [2.48, 0.83],
            [3.27, 0.51],
            [4.54, 0.29],
            [7.18, 0.19],
            [10.83, 0.155],
            [14.29, 0.189],
            [16.67, 0.24],
            [18.06, 0.34],
            [19.22, 0.54],
            [20.44, 0.88],
            [21.41, 0.98],
            [21.99, 0.86],
            [22.39, 0.54],
            [22.56, 0.26],
        ]
    )
    h, r = profile.T
    r *= 1.0 + ease((h - 2.8) / 3.0) * (0.37 + 0.32 * ease((19.5 - h) / 3.0))
    theta = np.arange(8) * np.pi * 0.25
    dx = np.cos(theta) * r[:, None]
    dz = np.sin(theta) * r[:, None]
    origin = np.array([26.46, -45.36, -87.0])
    line = origin + down * (h * 1.163)[:, None]
    line[:, 2] -= 1.08 * ease(h / 2.41)
    band = line[:, None, :] + dx[..., None] * wide + dz[..., None] * depth
    p = np.vstack([origin, band.reshape(-1, 3), line[-1] + 0.089 * down])
    grid = np.arange(1, len(p) - 1).reshape(-1, 8)
    k = np.roll(grid, -1, axis=1)

    def stack(x, y, z):
        return np.stack(np.broadcast_arrays(x, y, z), axis=-1).reshape(-1, 3)

    f = np.vstack(
        [
            stack(0, k[0], grid[0]),
            stack(grid[:-1], k[:-1], grid[1:]),
            stack(k[:-1], k[1:], grid[1:]),
            stack(len(p) - 1, grid[-1], k[-1]),
        ]
    )
    # Slide in depth until the hidden shoulder sits tangent to the lip.
    lo = 0.0
    hi = 7.0
    for _ in range(15):
        m = 0.5 * (lo + hi)
        if skin.overlap(bvh(p - [0.0, 0.0, m], f)):
            lo = m
        else:
            hi = m
    p = delivered(p - [0.0, 0.0, hi + 0.057])
    uv = np.c_[np.r_[0.0, dx.ravel(), 0.0], np.r_[0.0, h.repeat(8), 22.65]]
    return p, f, (uv[:, ::-1] * [15.0, 6.8] + [199.0, 512.0]) / [768.0, 1024.0]


# number of samples and span on the hand-traced ridge.
RIDGES = [
    (0, 0, 7, 19),
    (0, 8, 15, 16),
    (1, 1, 6, 12),
    (2, 1, 5, 11),
    (7, 1, 6, 11),
    (11, 5, 8, 14),
    (20, 8, 15, 18),
    (22, 1, 5, 10),
    (30, 2, 7, 13),
]


def edge(skin, index, start, end, count, width):
    from mathutils import Vector

    path = guide_xy(TRACKS[index][1][start : end + 1])
    u = np.linspace(0.0, 1.0, count)
    d = np.r_[0.0, np.linalg.norm(np.diff(path, axis=0), axis=1).cumsum()]
    xy = np.stack([np.interp(u * d[-1], d, x) for x in path.T], axis=1)
    side = unit(np.gradient(xy, axis=0))[:, ::-1] * [1.0, -1.0]
    w = (
        width
        * (0.41 + 0.59 * np.sin(12.0 * u + index) ** 2)
        * (0.26 + 0.74 * ease(np.minimum(u, 1.0 - u) / 0.186))
    )
    drift = side[:, None, :] * w[:, None, None] * np.array([-0.84, 0.05, 1.17])[None, :, None]
    q = (xy[:, None, :] + drift).reshape(-1, 2)
    z = []
    for a, b in q:
        hit = skin.ray_cast(Vector((a, b, -180.0)), Vector((0.0, 0.0, 1.0)), 152.0)[-1]
        if hit is None:
            raise ValueError("missing cheek")
        z.append(hit - 180.0)
    p = np.c_[q, z]
    col = np.arange(count * 3).reshape(-1, 3)[:-1, :-1].ravel()
    t = np.vstack([np.c_[col, col + 3, col + 1], np.c_[col + 1, col + 3, col + 4]])
    if normal(p, t)[:, 2].mean() > 0.0:
        t = t[:, ::-1]
    p[:, 2] -= np.tile([0.04, 0.0, 0.16], count) * np.repeat(w / 0.44, 3)
    uv = np.stack(np.meshgrid([552.0, 562.0, 574.0], 501.0 + u * 21.0), axis=2).reshape(-1, 2)
    return p, t, uv / [768.0, 1024.0]


def beads(v, t):
    skin = bvh(v, t)
    p, f, uv = tear(skin)
    if skin.overlap(bvh(p, f)) or len(self_hits(p, f)):
        raise ValueError("teardrop")
    vertices = [p]
    faces = [f]
    coords = [uv]
    other = [bvh(p, f)]
    for i, j, k, count in RIDGES:
        for w in [0.42, 0.31, 0.25]:
            q, tri, field = edge(skin, i, j, k, count, w)
            if len(self_hits(q, tri)):
                continue
            align = (normal(q, tri) * unit(vertex_normals(q, tri)[tri].mean(1))).sum(1)
            if align.min() < 0.24:
                continue
            for step in range(17):
                p = delivered(q - [0.0, 0.0, 0.05 + step * 0.033])
                obj = bvh(p, tri)
                if skin.overlap(bvh(p + [0.0, 0.0, 0.029], tri)) or any(
                    m.overlap(obj) for m in other
                ):
                    continue
                faces.append(tri + sum(map(len, vertices)))
                vertices.append(p)
                coords.append(field)
                other.append(obj)
                break
            else:
                continue
            break
        else:
            raise ValueError(f"ridge {i}")
    return np.vstack(vertices), np.vstack(faces), np.vstack(coords)
