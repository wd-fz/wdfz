"""Re-cut the three layers of the schoolgirl's jacket from existing panel loops."""

import numpy as np
from meshutil import adjacency
from scipy.interpolate import CubicSpline, PchipInterpolator

from .shape import avg, bell, ease, improve, unit


def boundary(v, t):
    e, c = np.unique(
        np.sort(np.vstack([t[:, [0, 1]], t[:, [0, 2]], t[:, [1, 2]]]), 1),
        axis=0,
        return_counts=True,
    )
    j = np.unique(e[c == 1])
    j = j[(v[j, 1] > 1360) & (v[j, 1] < 1464)]
    phi = np.arctan2(v[j, 0], -v[j, 2] - 36.0)
    j = j[np.argsort(phi)]
    if not np.all(adjacency(t, len(v))[j, np.roll(j, -1)].A1):
        raise ValueError("ring")
    return j


def lowerzip(v):
    q = v.copy()
    x, y, z = v.T
    reach = bell(x, 0.0, 58.0) * ease((-z - 21.0) / 49.0)
    begin = ease((y - 1254.0) / 159.0)
    q[:, 1] -= (36.0 * reach + 3.1 * ease((88.0 - abs(x)) / 48.0)) * begin
    q[:, 2] -= reach * ease((y - 1320.0) / 95.0) * (30.3 + 0.41 * (z + 79.0))
    q[:, 0] += np.sign(x) * 4.3 * bell(abs(x), 55.0, 25.0) * begin * ease((3.0 - z) / 52.0)
    return q


def join(v, t, shirt, s, knit, grid):
    """Link 86 neck and 40 coat segments by a ring with 80 stations.

    Six neck points fall at the midpoints of the rim. The lower ring
    bisects each coat segment. Retain the centre-back UV split.
    """
    nh = boundary(v, t)
    c = boundary(shirt, s)
    assert len(nh) == 86 and len(c) == 40
    top = v[nh]
    q = v.copy()
    x, _, z = top.T
    ang = np.unwrap(np.arctan2(x, -z - 36.0))
    holes = [15, 16, 23, 39, 40, 84]
    chosen = np.delete(np.arange(86), holes)
    ordered = top[chosen]
    phase = np.linspace(-np.pi, np.pi, 80, endpoint=False)
    theta = 0.77 * ang[chosen] + 0.23 * phase
    new = ordered.copy()
    new[:, 0] = 41.5 * np.sin(theta)
    new[:, 2] = -36.0 - 47.7 * np.cos(theta)
    new[:, 1] += (1.0 + np.cos(theta)) * 2.6
    for _ in range(3):
        new[:] = new * 0.67 + 0.165 * (np.roll(new, 1, axis=0) + np.roll(new, -1, axis=0))
    result = np.column_stack(
        [np.interp(np.arange(86), chosen, values, period=86) for values in new.T]
    )
    # Smooth the neckline displacement into the back of the neck.
    A = avg(t, len(v))
    delta = np.zeros_like(q)
    for _ in range(18):
        delta[nh] = result - top
        delta = 0.42 * delta + 0.56 * (A @ delta)
    delta[nh] = result - top
    q += delta
    outer = lowerzip(shirt)
    foot = outer[c]
    low = np.stack([foot, 0.5 * (foot + np.roll(foot, -1, axis=0))], axis=1).reshape(80, 3)
    a = np.linspace(0.0, 1.0, 20)[:, None, None]
    j0 = (1.0 - a) * low[None] + a * new[None]
    band = knit.copy()
    band[grid] = np.concatenate([j0, j0[:, 0:1]], axis=1)
    return q, outer, band


def fold(v, t, ix):
    station = [0.0, 3.0, 7.0, 11.0, 15.0, 19.0, 23.0, 27.0, 31.0, 35.5]
    # Left half in mm from the zipper. Each sweep goes from tip to back centre.
    hem = [
        [8, -22, -111],
        [18, -18, -107],
        [35, -5, -94],
        [50, 14, -78],
        [56, 28, -56],
        [55, 42, -34],
        [51, 51, -12],
        [42, 55, 9],
        [25, 56, 22],
        [0, 56, 27],
    ]
    stand = [
        [32, 9, -95],
        [39, 16, -89],
        [47, 26, -76],
        [54, 38, -61],
        [55, 50, -43],
        [51, 59, -25],
        [46, 64, -8],
        [37, 67, 7],
        [22, 68, 18],
        [0, 68, 22],
    ]
    roll = [
        [48, 43, -74],
        [52, 48, -63],
        [54, 55, -52],
        [54, 62, -40],
        [52, 67, -27],
        [48, 71, -13],
        [41, 75, 0],
        [32, 77, 11],
        [19, 78, 19],
        [0, 78, 23],
    ]
    crest = [
        [50, 48, -78],
        [56, 53, -65],
        [58, 60, -54],
        [58, 67, -41],
        [56, 72, -27],
        [51, 76, -12],
        [45, 79, 2],
        [35, 81, 15],
        [21, 82, 23],
        [0, 82, 27],
    ]
    fall = [
        [51, 47, -85],
        [60, 52, -71],
        [64, 59, -58],
        [65, 66, -44],
        [63, 71, -28],
        [57, 75, -11],
        [50, 78, 6],
        [39, 80, 19],
        [23, 81, 28],
        [0, 81, 32],
    ]
    slope = [
        [46, 31, -101],
        [59, 36, -90],
        [74, 42, -78],
        [83, 51, -57],
        [81, 60, -34],
        [72, 67, -9],
        [61, 70, 12],
        [47, 72, 28],
        [28, 73, 39],
        [0, 73, 43],
    ]
    leaf = [
        [29, 1, -115],
        [52, 12, -111],
        [81, 20, -98],
        [97, 24, -77],
        [99, 37, -44],
        [88, 52, -10],
        [72, 59, 18],
        [53, 62, 36],
        [30, 63, 45],
        [0, 63, 49],
    ]
    rim = [
        [9, -23, -117],
        [41, -14, -114],
        [85, -7, -107],
        [104, 0, -87],
        [105, 23, -53],
        [91, 42, -14],
        [74, 53, 17],
        [55, 57, 36],
        [31, 58, 47],
        [0, 58, 51],
    ]
    rows = np.array([hem, stand, roll, crest, fall, slope, leaf, rim])
    opposed = rows[:, -2::-1] * [-1.0, 1.0, 1.0]
    knots = np.r_[station, 71.0 - np.array(station)[-2::-1]]
    paths = CubicSpline(knots, np.concatenate([rows, opposed], axis=1), axis=1)(np.arange(72))
    p = PchipInterpolator([0, 3, 5, 6, 7, 9, 12, 13], paths, axis=0)(np.arange(14)) * [
        -1.0,
        1.0,
        1.0,
    ] + [0.0, 1400.0, 0.0]
    j = np.minimum(np.arange(72), 71 - np.arange(72))[None, :]
    h = np.arange(14)[:, None]
    time = h + 1.18 * ease((j - 8.0) / 8.0) * ease((5.0 - h) / 5.0)
    interp = CubicSpline(np.arange(14), p, axis=0)
    p = interp(time)[:, np.arange(72), np.arange(72)]
    p[:, :, 2] -= 6.6 * bell(h, 13.0, 2.9) * bell(j, 0.0, 7.4)
    for _ in range(2):
        p[1:-1] += 0.16 * (p[2:] + p[:-2] - 2.0 * p[1:-1])
    n = unit(np.cross(np.gradient(p, axis=1), np.gradient(p, axis=0)))
    q = v.copy()
    q[ix] = np.stack([p + 1.04 * n, p - 1.04 * n])
    return improve(v, t, q, 0.242)
