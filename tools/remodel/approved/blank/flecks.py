"""Small shards of oxidised skin caught at either break in the brittle shell."""

import numpy as np
from pupils.shape import unit
from wraith.linen import grid

from . import crazing, oval


def chip(tile, i, j, span, reach, lean):
    # Follow the local plane of the upper lip and turn under.
    a, b = tile[i, j : j + 2]
    c, d = tile[i + 1, j : j + 2]
    n = unit(np.cross((d - b) + (c - a), b - a))
    if n[2] > 0:
        n = -n
    forward = unit(np.array([a[0] * 1.45, 0.0, a[2]]))
    n = unit(n * 0.24 + forward * 0.76)
    x = unit(b - a) * span * 0.5
    y = np.array([0.0, reach, 0.0])
    mid = (a + b) * 0.5
    footprint = np.array(
        [
            [-0.97, 0.01],
            [-0.72, 0.19],
            [0.39, 0.18],
            [1.0, 0.04],
            [0.64, -0.28],
            [lean, -1.0],
            [-0.91, -0.52],
        ]
    )

    def outline(size, offset):
        u, h = footprint.T * size
        return mid + u[:, None] * x + h[:, None] * y + (offset - 0.43 * h)[:, None] * n

    v = np.vstack(
        [
            outline(0.91, 0.083),
            outline(1.0, 0.53),
            outline(0.87, 0.92),
            mid - 0.23 * y + 0.35 * n,
            mid - 0.22 * y + 1.03 * n,
        ]
    )
    ns = len(footprint)
    t = grid(3, ns)
    t = (t // (ns + 1) * ns + t % (ns + 1) % ns)[:, ::-1]
    k = np.arange(ns)
    top = np.c_[2 * ns + k, 2 * ns + np.roll(k, -1), np.full(ns, 3 * ns + 1)]
    bottom = np.c_[np.roll(k, -1), k, np.full(ns, 3 * ns)]
    return v, np.vstack([t, top, bottom])


def scatter():
    tile = crazing.slab(oval.surface())
    tips = [
        (7, 6, 3.67, 3.43, -0.16),
        (7, 11, 3.13, 2.37, 0.34),
        (7, 12, 5.26, 3.81, 0.31),
        (7, 16, 1.91, 1.74, 0.064),
        (7, 20, 4.14, 3.57, 0.39),
        (7, 25, 2.9, 3.29, -0.53),
        (7, 31, 2.52, 3.91, -0.64),
        (12, 18, 3.15, 2.51, 0.51),
    ]
    parts = []
    for item in tips:
        v, t = chip(tile, *item)
        parts.append((v, t + len(v) * len(parts)))
    return [np.vstack(q) for q in zip(*parts)]
