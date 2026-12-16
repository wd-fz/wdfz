"""The garage figure's crooked bite. The tooth row is curved in all three planes."""

import numpy as np
from pupils.shape import ease

from .grimace import center


def crowns():
    # The fourth ring ends inside the gum. Four bevels leave room for a
    # staggered second row under the source's 1000-face tooth budget.
    vertices = []
    faces = []
    ring = np.arange(1, 33).reshape(4, 8)
    nxt = np.roll(ring, -1, axis=1)

    def block(a, b, c):
        return np.stack(np.broadcast_arrays(a, b, c), axis=-1).reshape(-1, 3)

    f = np.vstack(
        (
            block(0, ring[0], nxt[0]),
            block(nxt[:-1], ring[:-1], ring[1:]),
            block(nxt[:-1], ring[1:], nxt[1:]),
            block(33, nxt[-1], ring[-1]),
        )
    )
    phi = np.arange(8) * np.pi * 0.25 + 0.125 * np.pi
    curve = lambda x: np.sign(x) * np.abs(x) ** 0.58
    dz = np.r_[0.0, (np.array([[1.27], [1.82], [2.47], [1.56]]) * curve(np.sin(phi))).ravel(), 0.0]
    width = np.r_[
        0.0, (np.array([[0.363], [0.477], [0.492], [0.36]]) * curve(np.cos(phi))).ravel(), 0.0
    ]
    along = np.r_[-0.017, np.repeat([0.0, 0.077, 0.431, 0.714], 8), 0.84]
    for side, edges, chips in (
        (
            1,
            [-27.8, -21.7, -15.6, -8.6, -0.32, 7.79, 14.9, 20.64, 26.44],
            [0.8, 0.33, 1.42, 0.19, 0.34, 0.76, 0.42, 0.89],
        ),
        (
            -1,
            [-26.6, -20.0, -13.2, -6.87, -0.55, 5.78, 12.49, 19.1, 25.65],
            [0.42, 0.77, 0.26, 0.18, 0.18, 0.54, 1.42, 0.83],
        ),
    ):
        for i, (l, r) in enumerate(zip(edges, edges[1:])):
            dx = width * (r - l)
            x = (l + r) * 0.5 + dx + 0.173 * np.sin(3.73 * i + 0.62 * side) * (along - 0.48)
            y = center(x) - 0.73 + 0.43 * np.sin(x * 0.147)
            nick = ease((0.28 - along) / 0.29) * ease((-dz - 0.1) / 1.12)
            slope = 0.19 * np.sin(2.47 * i + 0.64 * side)
            crown = chips[i] + along * (9.45 - 0.125 * abs(x))
            crown += nick * (0.81 * np.maximum(0.0, np.sin(i + 0.87 * dx)) ** 3 + slope * dx)
            crown += 0.35 * (i in (1, 6)) * np.abs(dx)
            y += side * crown
            z = -94.2 + 0.0181 * x * x + dz + (0.79 - 0.76 * side)
            z += 0.51 * np.sin(3.97 * i + side * 0.57) + along * 0.84 + dx * 0.126 * np.sin(1.4 * i)
            z += 0.58 * np.sin(0.48 * x) + 0.54 * np.sin(0.87 * i) * along
            faces.append((f if side > 0 else f[:, ::-1]) + 34 * len(vertices))
            vertices.append(np.c_[x, y, z])
    return np.vstack(vertices), np.vstack(faces)


def shorten_roots(q, f):
    # One shared vertex on the hidden edge of each root. Preserve the full
    # cross-section of the exposed cutting edges at the front.
    q = q.reshape(-1, 34, 3)
    q[:, 26] = (q[:, 26] + q[:, 27]) * 0.5
    keep = np.arange(q.shape[0] * 34) % 34 != 27
    f = (keep.cumsum() - 1)[f]
    return q.reshape(-1, 3)[keep], f[(np.diff(np.sort(f, axis=1), axis=1) != 0).all(1)]


def fit(v, t):
    from .expression import recess

    q, f = crowns()
    return seat(v, t, recess(q), f)


def seat(v, t, q, f):
    from mathutils import Vector
    from pupils.shape import bvh

    skin = bvh(v, t)
    for index, p in enumerate(q.reshape(-1, 34, 3)):
        side = 1.0 if index < 8 else -1.0
        axis = Vector((0.0, side, 0.0))
        gap = np.array([skin.ray_cast(Vector(pt), axis, 28.0)[-1] for pt in p[17:]])
        if gap.dtype == object or gap.min() <= 0.09:
            raise ValueError(f"tooth {index} missing socket {gap}")
        w = np.r_[np.full(8, 0.227), np.full(8, 0.79), 1.0]
        p[17:, 1] += side * w * (gap - 0.07)
    q, f = shorten_roots(q, f)
    if skin.overlap(bvh(q, f)):
        raise ValueError("crown exceeds oral cavity")
    return q, f
