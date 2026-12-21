"""Normalized four-influence weights in the existing patroller skeleton."""

import numpy as np
from pupils.shape import ease


def trunk(p):
    x, y, z = p.T
    upper = ease((y - 1011.0) / 277.0)
    bend = ease((y - 878.0) / 237.0)
    lower = ease((1004.0 - y) / 192.0)
    side = ease((x + 108.0) / 216.0)
    free = ease((870.0 - y) / 145.0)
    side += (np.where(x > 0.0, 1.0, 0.0) - side) * free
    spine = (1.0 - upper) * bend * (1.0 - lower)
    hips = (1.0 - upper) * (1.0 - bend) * (1.0 - lower)
    j = np.zeros((len(p), 4), int)
    j[:, 1:] = [1, 2, 19]
    j[y < 1006.0, 2] = 10
    w = np.c_[hips, spine, upper + lower * side, lower * (1.0 - side)]
    k = y < 700.0
    blend = (0.60 + 0.157 * ease((z[k] + 24.0) / 167.0)) * ease((700.0 - y[k]) / 401.0)
    j[k] = [11, 20, 10, 19]
    a = side[k]
    w[k] = np.c_[blend * a, blend * (1.0 - a), (1.0 - blend) * a, (1.0 - blend) * (1.0 - a)]
    return j, w


def arm(p, sign):
    w, h, _ = p.shape
    x, y, z = p.reshape(-1, 3).T
    j = np.tile([2, 6, 7, 0] if sign == 1 else [2, 15, 16, 0], (len(x), 1))
    turn = np.repeat(np.linspace(0.0, 1.0, w), h)
    under = ease((215.0 - abs(x)) / 49.0)
    free = ease((turn - 0.043) / (0.229 + under * 0.165)) * ease((1526.0 - y) / 138.0)
    elbow = ease((1248.0 - y) / 163.0)
    return j, np.c_[1.0 - free, free * (1.0 - elbow), free * elbow, np.zeros(len(y))]
