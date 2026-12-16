"""Recover eyelids, eye surfaces, lips and ears from the matched guide."""

import numpy as np
from meshutil import adjacency, vertex_normals
from pupils.eyes import fit_dome
from pupils.shape import (
    avg,
    bell,
    ease,
    gentle,
    improve,
    repair,
    unit,
)
from scipy.sparse.csgraph import dijkstra

from .topology import angle, order, root, seam


def boundaries(t):
    e = np.r_[t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]
    k, c = np.unique(np.sort(e), axis=0, return_counts=True)
    return k[c == 1]


def globe(x, t):
    edge = np.unique(boundaries(t))
    level = dijkstra(adjacency(t, len(x)), indices=edge, min_only=True, unweighted=True).astype(int)
    theta = np.zeros(len(x))
    u = np.zeros_like(x)
    c = x[:, :2].copy()
    for i in range(level.max() + 1):
        sel = level == i
        delta = c[sel] - c[sel].mean(0)
        a, b = np.linalg.eigh(delta.T @ delta / len(delta))
        polar = delta @ b @ np.diag(1.0 / np.sqrt(2.0 * a)) @ b.T
        theta[sel] = np.arctan2(polar[:, 1], polar[:, 0])
    r = np.deg2rad(
        np.array(
            [
                142.0,
                127.0,
                112.0,
                97.0,
                82.0,
                68.0,
                53.0,
                37.0,
                26.0,
                20.0,
                15.0,
                10.0,
                6.0,
                3.5,
                1.4,
            ]
        )
    )[level]
    u[:] = np.c_[np.cos(theta) * np.sin(r), np.sin(theta) * np.sin(r), -np.cos(r)]
    return u


def lids(v):
    x, y, z = v.T
    a = abs(x)
    h = y - 1618.68 - 0.285 * np.sign(x)
    d = a - 31.0
    weight = ease((27.0 - abs(d)) / 17.0) * ease((19.0 - abs(h)) / 14.0) * ease((-z - 63.0) / 21.0)
    return (
        np.c_[
            0.16 * d * np.sign(x),
            0.095 * h + 0.085 * bell(h, 0.0, 6.0) - 0.12 * bell(d, -4.0, 4.0),
            0.22 * bell(h, 0.0, 4.0),
        ]
        * weight[:, None]
    )


def lenses(v, t, x, f):
    def area(u, t):
        a, b, c = u[t].transpose(1, 0, 2)
        return np.linalg.norm(np.cross(b - a, c - a), axis=1)

    out = x.copy()
    for i, c in enumerate([[-30.85, 1617.9, -91.83], [31.21, 1618.35, -92.35]]):
        m = x[:, 0] < 0 if i == 0 else x[:, 0] > 0
        s = (np.cumsum(m) - 1)[f[m[f].all(1)]]
        u = globe(x[m], s)
        c = np.array(c)
        a0 = area(x[m], s)
        for it in range(16):
            q = fit_dome(v, t, c, u, s, 12.55)
            r = area(q, s) / a0
            if r.min() > 0.218:
                break
            p = improve(x[m], s, q.copy(), 0.238)
            u = unit(u + 1.26 * (unit(p - c) - u))
        out[m] = q
    return out


def line(v, t, p, valid):
    x, y, z = v.T
    px, py, pz = p.T
    px = abs(px)
    side = np.sign(x)
    a = abs(x)
    q = v.copy()
    # Neck to curved mandible, temple to cheek
    outer = ease((a - 29.0) / 26.0) * ease((-z + 9.0) / 45.0) * ease((z + 120.0) / 24.0)
    cheek = bell(y, 1563.0, 35.0) * outer
    q[:, 0] -= side * (
        3.9 * cheek
        + 1.2 * outer * bell(y, 1597.0, 32.0)
        + 1.1 * bell(a, 46.0, 12.0) * bell(y, 1553.0, 34.0) * bell(z, -92.0, 25.0)
    )
    q[:, 0] += 0.98 * bell(y, 1516.0, 23.0) * bell(z, -19.0, 39.0)
    q[:, 0] += 2.3 * side * bell(y, 1523.0, 18.0) * bell(z, -74.0, 40.0) * ease((a - 18.0) / 29.0)
    q[:, 2] += 2.7 * bell(y, 1558.0, 27.0) * bell(a, 49.0, 15.0) * bell(z, -86.0, 27.0)
    q[:, 2] += 0.88 * bell(y, 1549.0, 13.0) * bell(x, 0.0, 29.0) * ease((-z - 89.0) / 23.0)
    q[:, 1] += 1.42 * cheek
    jaw = bell(y, 1527.0, 28.0) * bell(z, -55.0, 53.0) * ease((a - 20.0) / 26.0)
    mental = bell(y, 1512.0, 18.0) * bell(z, -102.0, 27.0)
    # Reopen the narrow fold on both lips using corresponding surface points.
    mouth = (
        ease((32.0 - a) / 10.0)
        * ease((y - 1535.0) / 10.0)
        * ease((1567.0 - y) / 12.0)
        * ease((-z - 87.0) / 15.0)
        * valid
    )
    dst = np.c_[
        p[:, 0] * 1.038,
        1548.35 + 0.922 * (py - 1525.0) + 0.27 * np.sin(x * 0.17),
        -119.3 + 0.94 * (pz + 151.0) + 0.001 * a * a,
    ]
    q += 0.87 * mouth[:, None] * (dst - q)
    nose = bell(y, 1580.0, 13.0) * bell(x, 0.0, 16.0) * ease((-z - 105.0) / 12.0)
    q[:, 2] += 1.46 * bell(y, 1583.0, 9.0) * bell(x, 0.0, 6.0) * ease((-z - 113.0) / 14.0)
    q[:, 0] += np.tanh(x * 0.4) * 0.93 * nose
    q[:, 1] += 0.84 * nose * ease((1582.0 - y) / 5.0)
    u = bell(a, 46.0, 18.0) * bell(z, -88.0, 36.0) * bell(y, 1564.0, 37.0)
    smooth = np.maximum.reduce([0.82 * jaw, 0.53 * mental, 0.33 * nose, 0.46 * cheek, 0.45 * u])
    gentle(t, q, smooth, 7)
    # Restore the rim and concha below the metal temple.
    pinna = (
        valid
        * ease((px - 48.0) / 12.0)
        * ease((py - 1532.0) / 18.0)
        * ease((1626.0 - py) / 19.0)
        * ease((pz + 84.0) / 19.0)
        * ease((-pz - 9.0) / 19.0)
    )
    Y = py - 1579.0
    Z = pz + 45.0
    ear = np.c_[
        side
        * (
            69.9
            + 0.896 * (px - 69.0)
            + 0.052 * Z
            + 0.01 * Y
            + 2.0 * bell(Y, -22.0, 7.0)
            - 1.8 * bell(Y, -12.0, 6.0)
        ),
        1583.0 + 0.92 * Y + 0.075 * Z + 0.35 * side,
        -19.0 + 1.016 * Z - 0.133 * Y + 0.43 * side,
    ]
    q += pinna[:, None] * (ear - q)
    gentle(t, q, pinna * (0.25 + 0.57 * bell(Y, -23.0, 9.0)), 3)
    gentle(t, q, 3.4 * pinna * (1.0 - pinna), 7)
    # Round the attached lobe in both axes, below the antihelix.
    u, h, d = q.copy().T
    lobe = (
        ease((1578.0 - h) / 14.0)
        * ease((h - 1545.0) / 11.0)
        * ease((abs(u) - 60.0) / 7.0)
        * ease((d + 46.0) / 12.0)
        * ease((1.0 - d) / 12.0)
    )
    q[:, 1] += lobe * (-3.25 + 0.116 * (abs(u) - 71.5) ** 2 + 0.022 * (d + 26.1) ** 2)
    q[:, 0] -= side * lobe * 2.1 * ease((abs(u) - 68.0) / 8.0)
    q[:, 0] += side * 0.97 * pinna * bell(Y, 12.0, 14.0) * ease((px - 69.0) / 11.0)
    q[:, 1] -= 1.72 * pinna * ease((Y - 17.0) / 10.0)
    gentle(t, q, 0.64 * lobe + 0.33 * pinna * ease((px - 68.0) / 10.0), 7)
    return q


def fit(d):
    v = d["v"]
    t = d["t"]
    h = d["guide"]
    q = line(v, t, h, d["paired"])
    q = root(q, d)
    q += lids(v)
    q = repair(v, t, q, 0.21)
    return dict(v=q, eyes=lenses(q, t, d["eyes"], d["eyes_t"]))


def form(v, t, ring):
    x, y, z = v.T
    q = v.copy()
    A = avg(t, len(v))
    k = order(v, t, ring)
    active = ease((14.0 - k) / 5.0) * (k > 0.0)
    phi = angle(v)
    a = np.abs(np.degrees(phi))
    start, r = seam(phi)
    side = ease((a - 51.0) / 37.0)
    nape = ease((a - 83.0) / 49.0)
    u = np.clip((y - start) / (1547.0 - start), 0.0, 1.0)
    # Two shallower arcs at the back of the neck. The lowest
    # section shares the shirt seam. Retain the muscle under the ear.
    pull = 6.4 - 4.3 * nape
    lift = 5.0 * (1.0 - nape)
    tone = 0.9 * bell(a, 105.0 - 36.0 * u, 18.0) - 0.6 * bell(a, 118.0 - 28.0 * u, 19.0)
    target = r - pull * np.sin(u * np.pi) + lift * u**2 + tone * np.sin(u * np.pi)
    radius = np.hypot(x, z + 15.0)
    guard = 1.0 - nape * (1.0 - ease((k - 1.0) / 2.0))
    smooth = active * side * ease((1545.0 - y) / 19.0) * guard
    q += (
        np.c_[np.sin(phi), np.zeros_like(y), -np.cos(phi)]
        * (0.69 * smooth * (target - radius))[:, None]
    )
    body = ease((1550.0 - y) / 20.0) * ease((z + 108.0) / 27.0)
    weight = active * body * guard
    # Smooth along the local normal to avoid sliding fine facial
    # features, then distribute the collar-to-throat transition.
    for _ in range(7):
        n = vertex_normals(q, t)
        bend = A @ q - q
        move = (bend * n).sum(1)
        q += weight[:, None] * (0.24 * move[:, None] * n + 0.11 * bend)
    # Laryngeal prominence below the hollow under the jaw. Carry the
    # paired tendons towards the base of the neck, away from the seam.
    lateral, height, depth = q.T.copy()
    arc = np.abs(lateral)
    relief = 2.61 * bell(arc, 0.0, 11.3) * bell(height, 1478.5, 13.0)
    relief += 1.31 * bell(arc, 0.0, 14.6) * bell(height, 1456.0, 21.0)
    relief += 1.23 * bell(arc, 18.0 + 0.38 * (height - 1439.0), 8.9) * bell(height, 1464.0, 57.0)
    q[:, 2] -= relief * ease((-depth - 15.0) / 29.0) * ease(k / 2.0)
    q = improve(v, t, q, 0.61)
    q[ring] = v[ring]
    return q
