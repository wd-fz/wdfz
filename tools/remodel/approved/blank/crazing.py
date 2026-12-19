"""Two superposed, chipped edges over the smooth black core of X03."""

import numpy as np
from pupils.shape import bell, ease, unit
from scipy.interpolate import CubicSpline, PchipInterpolator
from wraith.linen import grid

from . import oval

# Breaks traced on the original portrait island. The second fissure
# runs diagonally up across the first, fading under the parting.
EDGE = np.array(
    [
        (140, 444),
        (176, 434),
        (199, 393),
        (238, 380),
        (252, 353),
        (261, 352),
        (282, 333),
        (291, 328),
        (304, 333),
        (331, 331),
        (348, 339),
        (368, 343),
        (375, 350),
        (382, 367),
        (397, 361),
        (415, 363),
        (434, 389),
        (446, 397),
        (447, 411),
        (457, 407),
        (473, 398),
        (486, 406),
        (500, 390),
        (533, 358),
        (571, 383),
    ]
)
SPLIT = np.array(
    [
        (164, 360),
        (215, 329),
        (271, 306),
        (285, 292),
        (305, 301),
        (327, 307),
        (356, 296),
        (367, 291),
        (416, 283),
        (455, 284),
        (501, 305),
        (570, 310),
    ]
)


def traces(x):
    u = 303.0 - 2.995 * x
    h = (513.0 - np.interp(u, *EDGE.T)) / 3.17
    g = (513.0 - np.interp(u, *SPLIT.T)) / 3.17
    return h, g


def slab(q):
    # Regenerate only the anterior grid. Parallel contours follow
    # both steps, becoming ordinary facial rings near the temples.
    c = np.arange(18.0, 38.01, 0.5)
    r = CubicSpline(np.arange(oval.N), q, axis=1)(c)
    x = r[29, :, 0]
    phase = np.sin(4.165 * c + 0.7) + 0.53 * np.sin(7.29 * c + 1.1)
    h, g = traces(x)
    h += 1.02 * phase
    g = np.maximum(h + 8.27, g + 0.71 * np.sin(4.88 * c))
    y0 = r[22, :, 1]
    y1 = r[39, :, 1]
    border = ease((10.0 - abs(c - 28.0)) / 3.17)
    cuts = np.stack(
        [
            y0,
            y0 + 0.28 * (h - y0),
            y0 + 0.56 * (h - y0),
            y0 + 0.79 * (h - y0),
            h - 3.07,
            h - 1.25,
            h - 0.36,
            h + 0.53,
            h + 1.66,
            h + 0.46 * (g - h),
            g - 1.36,
            g - 0.371,
            g + 0.55,
            g + 2.12,
            g + 0.28 * (y1 - g),
            g + 0.55 * (y1 - g),
            g + 0.79 * (y1 - g),
            y1,
        ]
    )
    y = r[22:40, :, 1] + (cuts - r[22:40, :, 1]) * border
    # Three recessed samples along the lower edge, then a projecting
    # mineral lip. The sharpest points track the light chips in the plate.
    peel = (
        1.63
        + 0.39 * phase
        + 0.73 * bell(x, -27.0, 7.57)
        + 1.54 * bell(x, -49.0, 7.0)
        + 1.36 * bell(x, 6.0, 5.1)
    )
    slip = 1.53 + 0.46 * np.sin(2.012 * c) + 1.02 * bell(x, -4.0, 7.9)
    lip = ease((x + 60.0) / 22.0) * ease((38.0 - x) / 32.0)
    a = np.array(
        [
            0.0,
            0.0,
            0.0,
            0.0,
            0.0,
            -0.16,
            -0.32,
            0.8,
            1.0,
            0.27,
            0.0,
            0.0,
            0.0,
            0.0,
            0.0,
            0.0,
            0.0,
            0.0,
        ]
    )
    b = np.array(
        [
            0.0,
            0.0,
            0.0,
            0.0,
            0.0,
            0.0,
            0.0,
            0.0,
            0.0,
            0.0,
            -0.12,
            -0.27,
            0.84,
            1.0,
            0.32,
            0.0,
            0.0,
            0.0,
        ]
    )
    raised = (peel * a[:, None] + slip * lip * b[:, None]) * border
    p = np.stack(
        [PchipInterpolator(r[19:42, i, 1], r[19:42, i, :])(yy) for i, yy in enumerate(y.T)], axis=1
    )
    n = unit(np.cross(np.gradient(p, axis=0), np.gradient(p, axis=1)))
    return (p + raised[..., None] * n)[1:-1, 1:-1]


def border(a, b):
    # Double the sampling rate just across the raised lip.
    left, right = a[:-1], a[1:]
    i, j, k = b[:-1:2], b[1::2], b[2::2]
    return np.vstack([np.c_[left, i, j], np.c_[left, j, right], np.c_[right, j, k]])


def plate(v, t):
    core = slab(oval.surface())
    square = oval.N * np.arange(22, 40)[:, None] + np.arange(18, 39)
    idx = np.c_[
        square[1:-1, 0],
        len(v) + np.arange(core[:, :, 0].size).reshape(core.shape[:2]),
        square[1:-1, -1],
    ]
    inner = idx.ravel()[grid(len(idx), idx.shape[1] - 1)]
    base = border(square[0], idx[0])
    end = border(square[-1], idx[-1])[:, ::-1]
    t = np.vstack([t[~np.isin(t, square).all(1)], inner, base, end])
    return np.vstack([v, core.reshape(-1, 3)]), t
