"""Shallow irregular flakes caught along the cheek and below the left canine."""

import numpy as np
from pupils.shape import normal, unit

# Centres, footprint in local millimetres and the tip which lifts off.
TILES = [
    (-53.1, 7.8, 1.58, 1.64, 1.18),
    (-53.5, 10.41, 0.92, 0.46, -0.3),
    (-51.34, 2.36, 1.27, 2.12, 1.36),
    (-57.12, 2.86, 1.94, 0.87, 1.14),
    (-50.48, -3.45, 1.46, 2.5, 0.81),
    (-54.47, -1.46, 0.74, 1.14, -1.03),
    (-56.1, -2.78, 1.34, 0.66, -1.48),
    (-47.34, -8.73, 0.96, 1.61, -0.71),
    (-45.18, -9.19, 0.72, 1.62, 0.73),
    (-44.67, -16.04, 1.11, 1.65, 1.12),
    (-41.22, -15.26, 1.14, 2.4, -1.32),
    (-42.57, -22.72, 0.93, 1.84, -0.39),
    (-39.65, -20.06, 1.12, 0.93, 0.81),
    (-44.68, -28.77, 0.84, 1.54, 0.96),
    (-38.71, -31.58, 1.23, 1.32, -0.25),
    (-38.26, -36.94, 1.04, 0.69, 0.79),
    (-42.03, -37.62, 1.35, 0.57, -0.75),
    (-44.24, -40.81, 1.36, 1.54, 0.51),
    (-22.71, -32.44, 1.34, 2.01, 1.73),
    (-20.07, -31.57, 0.93, 1.24, -1.36),
    (-20.98, -34.47, 0.86, 0.97, -1.12),
    (-23.46, -35.76, 0.93, 1.14, 1.74),
    (-21.72, -38.37, 0.82, 1.23, 1.11),
    (-21.31, -42.36, 0.43, 0.97, -0.12),
    (-20.72, -47.83, 0.56, 0.63, 0.91),
    (-19.8, -52.16, 0.77, 1.61, -0.23),
    (-20.43, -55.1, 0.73, 0.94, 1.13),
    (-18.02, -59.88, 0.56, 1.44, 0.33),
    (-19.92, -64.29, 0.83, 1.27, 1.15),
    (43.21, -9.17, 0.76, 1.84, 0.29),
    (48.6, -14.87, 0.98, 1.43, -2.38),
    (45.07, -31.41, 1.37, 1.71, 0.76),
]


def bevels():
    i = np.arange(6)
    j = (i + 1) % 6
    return np.vstack(
        [
            np.c_[i, j, np.full(6, 12)],
            np.c_[i, i + 6, j + 6],
            np.c_[i, j + 6, j],
            np.c_[j + 6, i + 6, np.full(6, 13)],
        ]
    )


def scatter(v, t, tiles=TILES):
    from mathutils import Vector
    from pupils.shape import bvh

    skin = bvh(v, t)
    faces = bevels()
    rng = np.random.default_rng(77049)
    verts = []
    charts = []
    for k, (x, y, w, h, s) in enumerate(tiles):
        p, n, _, _ = skin.ray_cast(Vector((x, y, -180.0)), Vector((0.0, 0.0, 1.0)), 135.0)
        if p is None:
            raise ValueError(f"missing cheek {k}")
        n = np.asarray(n)
        a = unit(np.cross(n, [0.0, 1.0, 0.0]))
        b = unit(np.cross(a, n))
        phi = np.arange(6) * np.pi / 3.0 + s + rng.uniform(-0.21, 0.21, 6)
        radial = rng.uniform(0.67, 1.24, 6)
        u = radial * np.cos(phi)
        r = radial * np.sin(phi)
        foot = np.c_[u * w, r * h]
        lift = 0.235 + 0.11 * np.cos(phi - s)
        sheet = np.vstack(
            [np.c_[0.87 * foot, 0.0 * u], np.c_[foot, lift], [0.0, 0.0, -0.037], [0.0, 0.0, 0.359]]
        )
        for step in range(10):
            q = np.asarray(p) + sheet @ np.array([a, b, n]) + n * (0.081 + 0.056 * step)
            if not skin.overlap(bvh(q, faces)):
                break
        else:
            raise ValueError(f"unseated chip {k}")
        verts.append(q)
        # Dark underside, a pale bevel, then dry, finely powdered tops.
        mid = 199.0 + (k % 12) * 32.0
        uv = np.vstack(
            [
                np.c_[mid + u * 6.0, 505.0 + r * 1.31],
                np.c_[mid + u * 9.0, 516.0 + r * 3.26],
                [mid, 503.0],
                [mid, 519.0],
            ]
        )
        charts.append(uv / [768.0, 1024.0])
    return (
        np.vstack(verts),
        np.vstack([i * 14 + faces for i in range(len(verts))]),
        np.vstack(charts),
    )


def normals(q, f):
    # The bevel faces occupy only a small fraction of each chip. Give
    # them equal weight to keep both edges of the turn outward-facing.
    n = np.zeros_like(q)
    g = normal(q, f)
    for i in f.T:
        np.add.at(n, i, g)
    return unit(n)


def powder(pix):
    y, x = np.mgrid[496:528, 180:571]
    h = np.clip((y - 503.0) / 14.0, 0.0, 1.0)
    grain = np.sin(2.26 * x + 0.41 * y) + np.cos(1.49 * y + 0.71 * x)
    variance = np.floor((x - 183.0) / 32.0)
    tint = 71.1 + 42.0 * h + 4.3 * grain + 11.0 * np.sin(variance * 1.96 + h * 0.73)
    pix[496:528, 180:571] = tint[..., None] * [0.977, 0.993, 1.034]
