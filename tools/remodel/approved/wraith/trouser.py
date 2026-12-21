"""Separate trouser legs with working knees and a returned turn-up."""

import numpy as np
from pupils.shape import bell, ease
from scipy.interpolate import PchipInterpolator

from .linen import grid


def leg(sign):
    profile = np.array(
        [
            (1060.0, 67, 79, 72, 4),
            (940.0, 68, 81, 78, 6),
            (847.0, 68, 77, 85, 5),
            (730.0, 72, 81, 102, -5),
            (610.0, 73, 84, 112, -8),
            (525.0, 70, 86, 114, -10),
            (431.0, 71, 82, 117, -4),
            (390.0, 70, 78, 117, 1),
            (303.0, 67, 78, 120, 4),
            (247.0, 65, 74, 123, 6),
            (182.0, 65, 74, 126, 7),
            (133.0, 63, 71, 128, 7),
            (117.0, 64, 73, 128, 7),
            (106.0, 63, 72, 128, 7),
        ]
    )[::-1]
    h = np.r_[
        np.linspace(1060.0, 640.0, 12),
        608.0,
        575.0,
        546.0,
        520.0,
        493.0,
        465.0,
        434.0,
        400.0,
        364.0,
        327.0,
        290.0,
        263.0,
        238.0,
        216.0,
        197.0,
        180.0,
        162.0,
        146.0,
        129.0,
        114.0,
        107.0,
        105.0,
        110.0,
        119.0,
    ]
    rx, rz, cx, cz = PchipInterpolator(profile[:, 0], profile[:, 1:], axis=0)(h).T[:, :, None]
    hem = np.array([0.0, 2.0, 6.0, 8.0, 8.0])[:, None]
    rx[-5:] -= hem
    rz[-5:] -= hem
    rx += 3.0 * ease((203.0 - h[:, None]) / 88.0)
    rz += 7.0 * ease((211.0 - h[:, None]) / 103.0)
    a = np.linspace(-np.pi, np.pi, 25)[None, :]
    y = h[:, None]
    front = np.cos(a)
    xdir = np.sin(a)
    theta = a + 0.04 * np.sin(0.013 * y + 3.0 * a + sign)
    drape = 1.66 * np.sin(6.0 * theta + 0.42 * sign) + 1.31 * np.cos(9.0 * theta + 0.007 * y)
    knee = bell(y, 502.0, 88.0) * ease((0.67 - front) / 0.95)
    lower = bell(y, 193.0, 62.0)
    wave = np.sin(0.103 * y + 1.8 * xdir + sign * 0.96)
    r = drape + 4.4 * knee * wave
    r += lower * (6.1 * np.sin(2.7 * xdir + y * 0.137 + sign * 0.85) + 1.53 * np.cos(a * 5.0))
    r += 2.93 * bell(y, 347.0, 83.0) * np.sin(2.4 * xdir - 0.061 * y + sign)
    # Above the thigh the seat sits beneath both the shirt and the coat.
    x = (cx + xdir * (rx + r)) * sign
    z = cz - front * (rz + r)
    py = (
        y
        + knee * 4.73 * np.sin(3.0 * a + 0.009 * y)
        + lower * 5.42 * np.sin(2.0 * a + 0.06 * y + sign)
    )
    py += bell(y, 107.0, 42.0) * (6.8 + 6.15 * front + 3.0 * np.cos(3.0 * a + sign))
    py -= ease((190.0 - y) / 81.0) * 10.0
    py += 6.7 * ease((203.0 - y) / 101.0) * ease((front - 0.45) / 0.54)
    q = np.stack((x, py, z), axis=-1)
    q[:, -1] = q[:, 0]
    return q, grid(len(q), 24)[:, ::-sign]


def weights(v, sign):
    y = v[:, 1]
    knee = ease((620.0 - y) / 204.0)
    hip = ease((y - 816.0) / 165.0)
    j = np.tile([0, 10, 11, 0] if sign == 1 else [0, 19, 20, 0], (len(v), 1))
    return j, np.c_[hip, 1.0 - hip - knee, knee, np.zeros(len(y))]
