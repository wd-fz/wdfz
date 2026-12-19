"""Shredded outer twill and folded backing on the left profile of X02."""

import numpy as np
from pupils.shape import bell, ease
from wraith.linen import grid

from . import trench, trim


def join(a, b, u, v):
    # a and b are two polylines listed in the same direction. The
    # shorter row follows the old uncut border without a T junction.
    i = j = 0
    t = []
    while i + 1 < len(a) or j + 1 < len(b):
        left = i + 1 < len(a) and (j + 1 == len(b) or u[i + 1] + u[i] < v[j + 1] + v[j])
        if left:
            t.append([a[i], a[i + 1], b[j]])
            i += 1
        else:
            t.append([a[i], b[j + 1], b[j]])
            j += 1
    return np.array(t)


def paths():
    # Uneven selvedges meet below the fist, then diverge into a wedge
    # with a short crosswise spur and close just before the rolled hem.
    y = np.array(
        [
            36.0,
            37.0,
            38.0,
            38.63,
            39.0,
            39.68,
            40.38,
            40.93,
            41.52,
            42.12,
            42.48,
            42.77,
            43.33,
            43.87,
            44.27,
            44.68,
            45.15,
            45.76,
            46.33,
            46.8,
            47.13,
            47.47,
            47.96,
            48.65,
            49.21,
            49.63,
            50.0,
        ]
    )
    a = np.array(
        [
            51.5,
            51.5,
            51.48,
            51.41,
            51.29,
            51.16,
            50.82,
            50.55,
            50.3,
            50.13,
            49.8,
            49.68,
            49.5,
            49.36,
            49.12,
            48.82,
            48.56,
            48.45,
            48.08,
            47.17,
            48.23,
            48.72,
            49.54,
            49.39,
            50.43,
            50.81,
            51.0,
        ]
    )
    b = np.array(
        [
            51.5,
            51.5,
            51.48,
            51.48,
            51.58,
            51.51,
            51.64,
            51.83,
            51.78,
            51.92,
            52.18,
            51.85,
            51.7,
            51.62,
            51.53,
            51.32,
            51.38,
            51.31,
            51.37,
            51.63,
            51.58,
            51.43,
            51.5,
            51.32,
            51.46,
            51.13,
            51.0,
        ]
    )
    return y, a, b


def patch():
    y, lo, hi = paths()
    x = (lo + hi) * 0.5
    h = (hi - lo) * 0.5
    a = x - np.maximum(h, 0.34)
    b = x + np.maximum(h, 0.34)
    w = ease(h / 0.45)
    # Roll both cut edges inward. The linen underneath slumps into
    # irregular transverse folds between the two lips.
    foot = np.array([-0.76, -0.377, -0.095, 0.04, 0.115])
    lower = a[:, None] + foot
    higher = b[:, None] - foot[::-1]
    cols = np.c_[
        np.linspace(44.0, a - 0.76, 6)[1:-1].T,
        lower,
        x - 0.24 * (b - a),
        x + 0.24 * (b - a),
        higher,
        np.linspace(b + 0.76, 58.0, 6)[1:-1].T,
    ]
    rows = np.broadcast_to(y[:, None], cols.shape).copy()
    u = np.linspace(-1.0, 1.0, 20)[None, :]
    rows += 0.144 * np.sin(3.47 * y[:, None] + 3.17 * u) * np.exp(-2.8 * u**2) * w[:, None]
    rows[:, 9:11] += 0.152 * np.sin(2.29 * y[:, None] + 2.0 * u[:, 9:11]) * w[:, None]
    lift = 4.23 + 1.57 * np.sin(3.17 * y) + 1.27 * np.cos(5.11 * y)
    turn = np.array([0.04, 0.47, 0.94, 1.0, 0.38])
    relief = np.zeros_like(rows)
    relief[:, 4:9] = turn * lift[:, None] - [0.0, 0.0, 0.0, 1.41, 6.82]
    relief[:, 11:16] = turn[::-1] * (lift + 1.76 * np.sin(7.3 * y))[:, None] - [
        6.72,
        1.06,
        0.0,
        0.0,
        0.0,
    ]
    relief[:, 9:11] = -12.8 + 3.04 * np.cos(y[:, None] * 5.23 + 1.93 * u[:, 9:11])
    relief[:, 9:11] += 2.74 * bell(y[:, None], 42.73, 0.36)
    lining = np.zeros_like(rows)
    lining[:, 7:13] = [0.07, 0.84, 1.0, 1.0, 0.88, 0.045]
    fray = np.zeros_like(rows)
    fray[:, 5:15] = [0.14, 0.55, 1.0, 0.2, 0.0, 0.0, 0.24, 1.0, 0.53, 0.17]
    return rows, cols, relief * w[:, None], np.dstack((lining * w[:, None], fray * w[:, None]))


def open_seam(coat):
    v, t, uv, j, wt = coat
    rows, cols, relief, detail = patch()
    base = 35 * 69 + 44
    rim = base + np.arange(17)[:, None] * 69 + np.arange(15)[None, :]
    ids = np.arange(len(v), len(v) + rows.size).reshape(rows.shape)
    r = np.arange(35, 52)
    c = np.arange(44, 59)
    cut = np.isin(t, rim[1:-1, 1:-1]).any(1)
    cut |= np.isin(t, rim).all(1)
    f = np.vstack(
        [
            t[~cut],
            grid(len(rows), cols.shape[1] - 1)[:, ::-1] + len(v),
            join(rim[0], ids[0], c, cols[0]),
            join(ids[-1], rim[-1], cols[-1], c),
            join(ids[:, 0], rim[:, 0], rows[:, 0], r),
            join(rim[:, -1], ids[:, -1], r, rows[:, -1]),
        ]
    )
    q = trim.follow(v[: 60 * 69].reshape(60, 69, 3), rows, cols)
    q[:, :, 0] -= relief
    tex = trim.follow(
        uv[: 60 * 69].reshape(60, 69, 2), np.broadcast_to(rows[:, 0:1], rows.shape), cols
    )
    points = np.vstack([v, q.reshape(-1, 3)])
    cloth = (points, f, np.vstack([uv, tex.reshape(-1, 2)]), *trench.drape(points))
    marks = np.vstack([np.zeros((len(v), 2)), detail.reshape(-1, 2)])
    return cloth, marks, ids[3:-1][:, [7, 12]]
