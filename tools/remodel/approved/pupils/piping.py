"""Bind the two sewn cords to the hem and the fold, including during motion."""

import numpy as np
from finish_mesh import ease, unit

from .pattern import pattern


def bind(piece, q):
    """Use the existing chest, neck and clavicle slots without changing joint indices."""
    part, _, _, mask, b = piece
    x, y, z = q.T
    a = abs(x)
    side = ease((a - 7.0) / 76.0)
    front = ease((-z - 30.0) / 49.0)
    elevation = ease((y - 1403.0) / 83.0)
    neck = 0.31 + 0.15 * side + 0.073 * elevation
    shoulder = (0.17 + 0.074 * front) * side
    w = np.zeros((len(x), 23))
    w[:, 2] = 1.0 - neck - shoulder
    w[:, 3] = neck
    w[:, 5] = shoulder * (x > 0)
    w[:, 14] = shoulder * (x < 0)
    idx = part["JOINTS_0"][mask]
    m = w[b[:, None], idx]
    m /= np.maximum(1.0e-9, m.sum(1, keepdims=True))
    part["WEIGHTS_0"][mask] = m
    dense = np.zeros_like(w)
    dense[b] = (np.eye(w.shape[1])[idx] * m[:, :, None]).sum(1)
    return dense


def trim(a, lapel, q, w):
    index = pattern(lapel[1], lapel[2])
    x = a.by_name("R05_Piping")
    q = q[index[0]]
    rim = q[-1]
    edge = q[-2]
    w, w2 = w[index[0, -1]], w[index[0, -2]]
    facing = unit(np.cross(np.gradient(0.6 * rim + 0.4 * edge, axis=0), rim - edge))
    if facing[35, 2] < 0:
        facing *= -1.0
    positions = [rim + 0.55 * unit(rim - edge), 0.6 * rim + 0.4 * edge + 0.26 * facing]
    for h, (center, weight) in enumerate(zip(positions, [w, 0.6 * w + 0.4 * w2])):
        section = slice(432 * h, 432 * (h + 1))
        v = x["POSITION"][section].reshape(72, 6, 3)
        v += center[:, None] * 0.001 - v.mean(1, keepdims=True)
        ids = x["JOINTS_0"][section].reshape(72, 6, 4)
        dense = weight[np.arange(72)[:, None, None], ids]
        dense /= dense.sum(2, keepdims=True)
        x["WEIGHTS_0"][section] = dense.reshape(-1, 4)
