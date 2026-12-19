"""Overlapping sweeps at the temples, pulled into the knot at the back."""

import numpy as np
from wraith import locks

from .coif import COLS, ROWS

EDGE = [
    (4.49, 5.2, (2, 120, -89), (18, 95, -101), (23, 71, -95), (19, 56, -98)),
    (5.61, 4.2, (5, 126, -88), (22, 109, -94), (31, 91, -97), (38, 64, -98)),
    (6.17, 3.6, (16, 138, -70), (36, 119, -91), (48, 92, -88), (54, 57, -89)),
    (6.1, 4.4, (26, 130, -75), (51, 100, -82), (59, 68, -79), (64, 37, -74)),
    (5.94, 6.3, (39, 122, -81), (58, 94, -76), (68, 66, -72), (71, 39, -62)),
    (6.1, 3.7, (50, 115, -64), (67, 92, -52), (75, 65, -43), (77, 38, -37)),
    (6.42, 6.4, (52, 112, -65), (74, 78, -52), (80, 37, -31), (77, 5, -26)),
    (6.17, 3.1, (64, 94, -46), (80, 64, -36), (84, 37, -14), (78, 16, -18)),
    (5.12, 4.7, (66, 92, -37), (78, 73, -25), (81, 48, -20), (79, 26, -10)),
    (5.94, 5.4, (68, 81, -29), (84, 58, -14), (87, 29, 11), (82, 14, 22)),
    (3.77, 6.3, (71, 80, -19), (85, 52, -7), (85, 20, 5), (80, -13, 2)),
    (4.27, 7.2, (78, 67, 11), (82, 47, 30), (79, 25, 43), (72, 6, 47), (65, -19, 47)),
    (5.21, 5.1, (81, 73, 18), (87, 38, 35), (76, 7, 50), (60, -24, 54)),
    (4.49, 7.8, (74, 89, 39), (84, 57, 55), (73, 23, 64), (65, 1, 68), (49, -21, 63)),
    (4.06, 7.6, (63, 95, 54), (79, 68, 61), (78, 38, 55), (84, 17, 53), (77, -7, 54)),
]


def guides(top):
    fan = top[0][: 2 * ROWS * COLS].reshape(2, ROWS, COLS, 3)
    paths = []
    rest = []
    for j, side in enumerate([-1.0, 1.0]):

        def mirror(p, side=side):
            return [np.array(x) * [side, 1.0, 1.0] for x in p]

        for i, (w, l, *ps) in enumerate(EDGE):
            (paths if i < 11 else rest).append((w, l, *mirror(ps)))
        for row in range(2, 38, 2):
            col = (row * 3 + j * 7) % 9
            if row > 27:
                col = 0
            last = min(26, col + 20)
            ray = fan[j, row, np.linspace(col, last, 6).round().astype(int)]
            dest = paths if row in (4, 8, 12, 16, 22, 29) else rest
            dest.append((5.73 + 0.74 * np.sin(row * 1.2), 5.2 + 1.44 * np.sin(row * 2.1), *ray))
        for row in range(3, 37, 2):
            ray = fan[j, row, 7:29:4]
            rest.append((4.16, 6.38, *ray))
        for i in range(9):
            y = 159.0 + np.sin(1.73 * i + side) * 3.0
            z = -63.0 + i * 13.0
            ps = [
                [6.0, y - 8.0, z],
                [32.0, y + 9.0, z + 14.0],
                [56.0, y + 3.0, z + 22.0],
                [74.0, y - 21.0, z + 25.0],
                [86.0, y - 42.0, z + 47.0],
            ]
            rest.append((3.1, 9.61, *mirror(ps)))
    return paths + rest


def dress(top, v, t, panels):
    return locks.layers(
        top, panels, v, t, guides(top), 82486, (34, 56, 89, 63), (1.13, 1.0, 0.96, 1.0), flow
    )


def flow(q, depth, spokes):
    # Follow a continuous arc across the temple, including the fine ends
    # which otherwise bend suddenly when they run clear of the ear.
    from scipy.ndimage import gaussian_filter1d

    p = gaussian_filter1d(q, 0.91, axis=0, mode="nearest")
    p[0] = q[0]
    p[-1] *= 0.32
    p[-1] += 0.68 * q[-1]
    return p, depth
