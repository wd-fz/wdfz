"""Inlaid ears of X03. The lobe and helix share the head's boundary."""

import numpy as np
from pupils.shape import bell

from . import oval


def border(side):
    columns = oval.N * (0.5 + 0.25 * side) + side * np.arange(-3, 4)
    region = oval.N * np.arange(16, 34)[:, None] + columns.astype(int)
    rim = np.r_[region[:-1, -1], region[-1, :0:-1], region[:0:-1, 0], region[0, :-1]]
    return region, rim


def bowl(side):
    a = -1.14 + np.arange(96) * 2.0 * np.pi / 96.0
    s = np.sin(a)
    c = np.cos(a)
    lobe = bell(s, -1.0, 0.39)
    top = bell(s, 0.89, 0.45)
    back = 0.5 * (c + 1.0)
    foot = bell(c, -1.0, 0.35) * bell(s, -0.16, 0.47)
    root = bell(c, -0.87, 0.54) * bell(s, 0.56, 0.34)
    edge = bell(c, 0.83, 0.96)
    fork = bell(s, 0.64, 0.285) * bell(c, 0.72, 0.5) + bell(s, 0.45, 0.19) * bell(c, -0.81, 0.4)
    tragus = bell(c, -0.92, 0.28) * bell(s, -0.18, 0.232)
    notch = bell(c, -0.68, 0.3) * bell(s, -0.69, 0.183)
    antitragus = bell(s, -1.0, 0.23) * bell(c, -0.06, 0.44)
    lift = side * 0.97
    base = 71.65 + 3.63 * s - 2.5 * lobe + 0.56 * side
    roll = 9.9 + 6.0 * back + 1.3 * top - 2.0 * foot - 1.8 * lobe

    # The outer rim leans back, while the narrow entrance to
    # the concha sits further towards the jaw.
    def band(d, dy, dz, x, cx=5.1, cy=30.0):
        Y = cy + s * 30.2 * d + dy - 1.8 * c * s * d + lift
        Z = cx + (16.7 + 2.54 * s - 0.6 * lobe) * c * d + 0.225 * (Y - 30.0) + dz
        X = (x + 0.45 * s * c) * side
        return np.c_[X, Y, Z]

    rings = [
        band(1.20, 1.0, 0.0, base - 0.93),
        band(0.93, 0.0, 0.0, base + 0.86 + 2.0 * foot),
        band(1.02, 0.0, 0.65 * back, base + 0.56 * roll),
        band(1.018, 0.4, 0.49 * back, base + 0.87 * roll),
        band(0.922, 0.64, 0.0, base + roll),
        band(0.817, 0.57, -0.75 * root, base + 0.94 * roll - 1.12 * edge),
        band(0.737, 0.58, 0.0, base + 0.485 * roll + 5.06 * lobe + 1.78 * root + 2.0 * tragus),
        band(
            0.57,
            0.0,
            0.5 - 0.9 * tragus,
            base
            + 0.586 * roll
            + 2.0 * lobe
            + 2.28 * root
            + 1.21 * fork
            + 2.73 * tragus
            - 1.1 * notch,
        ),
        band(
            0.473,
            -0.78,
            1.0,
            base
            + 0.701 * roll
            - 4.0 * top
            + 1.33 * foot
            - 2.0 * root
            + 2.2 * fork
            + 3.33 * tragus
            - 1.75 * notch
            + 1.93 * antitragus,
            3.87,
            29.2,
        ),
        band(
            0.318,
            -0.66,
            1.4 + 1.18 * tragus,
            base
            + 0.66 * roll
            - 2.5 * top
            + 1.55 * fork
            + 2.9 * tragus
            - 2.15 * notch
            + 1.12 * antitragus,
            3.8,
            28.88,
        ),
        band(
            0.228,
            -0.92,
            1.22 + 0.55 * tragus,
            72.32 + 1.25 * s + 1.33 * back + 2.51 * tragus + 0.39 * side,
            3.54,
            27.73,
        ),
        band(0.136, -0.15, 0.0, 69.32 + 1.53 * s + 1.6 * back + 0.36 * side, 4.39, 26.75),
    ]
    # Retain more samples on the narrow rolled edge. Spend the
    # remaining face budget on the broken skin across the brow.
    return [r[::step] for step, r in zip([3] * 7 + [4] * 3 + [6, 8], rings, strict=True)]


def belt(a, b):
    n, m = len(a), len(b)
    path = []
    i = j = 0
    while i < n or j < m:
        q, r = a[i % n], b[j % m]
        if (2 * i + 1) * m < (2 * j + 1) * n:
            i += 1
            path.append([q, r, a[i % n]])
        else:
            j += 1
            path.append([q, r, b[j % m]])
    return np.array(path)


def install(v, t):
    for side in [-1, 1]:
        region, rim = border(side)
        faces = []
        for band in bowl(side):
            inner = len(v) + np.arange(len(band))
            faces.append(belt(rim, inner))
            v = np.vstack([v, band])
            rim = inner
        faces.append(np.c_[rim, np.full(len(rim), len(v)), np.roll(rim, -1)])
        v = np.vstack([v, [(68.99 + 0.36 * side) * side, 26.36 + side * 0.97, 3.33]])
        t = np.vstack([t[~np.isin(t, region).all(1)], np.vstack(faces)[:, ::side]])
    ids, f = np.unique(t, return_inverse=True)
    return v[ids], f.reshape(-1, 3)
