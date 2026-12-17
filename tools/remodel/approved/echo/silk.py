"""A narrow exposed part and changing streaks following each side of the crown."""

import numpy as np
from hollow.glaze import material
from meshutil import vertex_normals, weld
from pupils.shape import bell, ease, unit
from wraith import chart, sheen
from wraith.ink import encode, tint


def comb():
    pix = sheen.atlas()
    y, x = np.mgrid[:300, :768]
    rng = np.random.default_rng(63412)
    u = (x - 102.0) / 600.0
    v = (y - 3.0) / 288.0
    ridge = 6.28 * v
    sweep = (
        v
        + 0.015 * np.sin(13.0 * v + 5.0 * u)
        + 0.005 * np.sin(9.0 * ridge - 7.0 * u)
        + 0.0016 * np.cos(31.0 * ridge + 12.0 * u)
    )
    fine = np.sin(627.0 * sweep + 11.0 * u) + 0.76 * np.cos(772.0 * sweep - 7.0 * u)
    loose = 0.91 * np.sin(203.0 * sweep - 6.0 * u) + np.cos(134.0 * sweep + 1.7 * u)
    wave = np.sin(6.0 * ridge + 6.8 * u) + 0.71 * np.cos(14.0 * ridge - 9.1 * u)
    light = bell(u, 0.39 + 0.18 * np.cos(v * 13.0), 0.122) + 0.65 * bell(
        u, 0.77 - 0.11 * np.cos(v * 9.0), 0.13
    )
    glint = ease((fine + 0.43 * loose - 0.57) / 1.33)
    grit = rng.normal(size=u.shape)
    value = 12.43 + 3.4 * wave + 2.82 * loose + 3.45 * fine + 1.31 * grit
    value += light * (0.63 + 0.22 * wave) * (11.0 + 34.0 * glint)
    color = np.maximum(3.0, value)[..., None] * [0.91, 0.94, 1.08] + [1.0, 0.6, 1.4]
    # Let the nearly straight centre part show through, with strands
    # entering at different distances. Return to black above the nape.
    roots = bell(u, -0.003, 0.026) * ease((0.382 - v) / 0.065) * ease(v / 0.123)
    split = ease((0.026 - u + 0.003 * grit + 0.005 * fine) / 0.026)
    roots *= 0.47 + 0.51 * split
    color = tint(color, np.array([68.0, 58.0, 57.0]) + (6.0 * grit + 5.0 * fine)[:, :, None], roots)
    pix[:300] = color
    return pix


def crown(a, q, f, uv, first=8):
    p, g, b = weld(q, f, tol=0.0001)
    n = vertex_normals(p, g)[b]
    s, d = uv.T
    ripple = np.cos(82.0 * d - 8.0 * s) + 0.71 * np.sin(136.0 * d + 11.0 * s)
    weight = ease((s - 0.01) / 0.18) * ease((0.91 - s) / 0.21)
    norm = unit(n + (0.099 * ripple * weight)[:, None] * np.cross(n, [1.0, 0.0, 0.0]))
    u = uv * [0.781, 288.0 / 384.0] + [0.133, 3.0 / 384.0]
    chart.install(a.parts[first], q, f, u, norm)
    for i, r, m in [(8, 0.914, 0.884), (9, 0.862, 0.777), (10, 0.832, 0.74)]:
        material(a, first+i-8).update(
            baseColorTexture={"index": 3},
            baseColorFactor=[1.0, 1.0, 1.0, 1.0],
            roughnessFactor=r,
            metallicFactor=m,
        )
    encode(a, 3, comb())


def fringe_uv(v, j):
    from .fringe import STYLES

    count, n, m, _, _ = STYLES[j]
    k, i, s = np.mgrid[:count, :n, :m]
    t = i / (n - 1.0)
    shaft = 2.0 * np.pi * s / m
    dv = np.cos(shaft + 0.61)
    lane = (k % 3) + j * 2
    u = t * (0.88 + 0.07 * np.sin(k * 3.7)) + 0.061
    return np.stack([u, (306.0 + 12.0 * lane + 3.9 * dv) / 384.0], axis=-1).reshape(-1, 2)


def locks(a, pieces, loose=(), index=9):
    vs = []
    fs = []
    us = []
    for sets, lanes in [(pieces, fringe_uv), (loose, sheen.lane)]:
        for j, (v, t) in enumerate(sets):
            fs.append(t + sum(map(len, vs)))
            vs.append(v)
            us.append(lanes(v, j))
    chart.install(a.parts[index], np.vstack(vs), np.vstack(fs), np.vstack(us))
