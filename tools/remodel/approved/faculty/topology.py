"""Boundary loops, collar coordinates and edge distance."""

import numpy as np
from meshutil import adjacency
from pupils.shape import ease, gentle
from scipy.interpolate import PchipInterpolator
from scipy.sparse.csgraph import dijkstra


def loops(t):
    e = np.r_[t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]
    _, j, n = np.unique(np.sort(e), axis=0, return_index=True, return_counts=True)
    arc = dict(e[j[n == 1]])
    while arc:
        k = next(iter(arc))
        a = []
        while k in arc:
            a.append(k)
            k = arc.pop(k)
        assert k == a[0]
        yield np.array(a)


def order(v, t, ids):
    g = adjacency(t, len(v))
    level = dijkstra(g, indices=ids, min_only=True, unweighted=True)
    return level


def angle(v):
    x, y, z = v.T
    return np.arctan2(x, -z - 15.0)


def seam(ang):
    a = np.abs(np.rad2deg(ang))
    lev = [0.0, 12.0, 33.0, 60.0, 90.0, 130.0, 155.0, 180.0]
    height = PchipInterpolator(
        lev, [1407.0, 1413.0, 1434.0, 1450.0, 1466.5, 1481.0, 1485.0, 1486.0]
    )(a)
    radius = PchipInterpolator(lev, [66.0, 66.0, 62.5, 59.0, 57.0, 57.5, 59.0, 59.4])(a)
    return height + np.sin(ang) * 1.2, radius


def cylinder(phi, y, r):
    return np.c_[np.sin(phi) * r, y, -15.0 - r * np.cos(phi)]


def root(q, d):
    v = d["v"]
    t = d["t"]
    s = d["ring"]
    level = order(v, t, s)
    phi = angle(v)
    y, r = seam(phi)
    rear = ease((abs(phi) - 0.65) / 1.57)
    for i in range(5):
        idx = level == i
        h = y + [0.0, 21.0, 32.0, 43.0, 54.0][i] - rear * [0.0, 8.0, 10.0, 11.0, 11.0][i]
        rad = r - [0.0, 5.2, 6.2, 7.7, 8.4][i] + rear * [0.0, 0.9, 2.0, 3.0, 4.0][i]
        u = [1.0, 1.0, 0.85, 0.47, 0.21][i]
        q[idx] += u * (cylinder(phi, h, rad) - q)[idx]
    gentle(t, q, ease((6.0 - level) / 4.0) * (level >= 1) * 0.44, 3)
    return q
