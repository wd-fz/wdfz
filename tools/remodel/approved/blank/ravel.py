"""A ripped left sleeve opening out to a darker layer below the knitted surface."""

import numpy as np
from wraith import tear, warp


def open_shoulder(item):
    i = np.arange(len(item[0]))
    # Trace across the atlas cut and on to the back of the shoulder.
    x = ((i % 37 + 18) % 36) - 18.0
    y = i // 37
    # A loose tongue of fabric hangs into the opening between the
    # two splits. Keep the first ring around the armhole intact.
    top = np.interp(
        x,
        [-9, -7, -5, -4, -2, 0, 1, 3, 4, 5],
        [5.1, 3.9, 2.48, 3.37, 2.65, 2.06, 3.61, 2.39, 3.23, 4.49],
    )
    bottom = np.interp(
        x,
        [-9, -8, -6, -4, -3, -1, 0, 2, 3, 4, 5],
        [5.96, 7.15, 5.91, 6.36, 5.39, 4.58, 6.17, 6.64, 5.47, 6.25, 4.86],
    )
    d = np.maximum.reduce([top - y, y - bottom, -9.25 - x, x - 5.35])
    return tear.cut(item, True, d, coarse=True)


def anchors(a, items, sel, rim):
    offsets = np.cumsum([0] + [len(item[0]) for item in items])
    v = items[2][0][rim]
    pins = rim + offsets[2]
    edges = [pins[v[:, 2] < 0.0], pins[v[:, 2] >= 0.0], offsets[9] + 4 * 37 + np.arange(36)]
    ids = [np.searchsorted(sel, e) for e in edges]
    if any(np.any(sel[idx] != e) for idx, e in zip(ids, edges)):
        raise ValueError("X03 unused thread anchor")
    return warp.motion(a, ids, edges, (0, 2, 3, 4))
