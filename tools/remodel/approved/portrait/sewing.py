"""Fit the two shirt rims to independent skinned surfaces of R02."""

import numpy as np
from scipy.sparse.csgraph import connected_components

from finish_mesh import bell, ease
from meshutil import adjacency, weld

CENTER = np.array([-9.6, 0.0, -15.6])


def base(part, size):
    v = part["POSITION"].astype(float) * 1000.0
    q, t, inv = weld(v, part["indices"], tol=0.001)
    _, g = connected_components(adjacency(t, len(q)))
    t = t[(np.bincount(g)[g[t]] == size).all(1)]
    wi = np.eye(23)[part["JOINTS_0"]]
    weights = np.zeros((len(q), 23))
    weights[inv] = (wi * part["WEIGHTS_0"][:, :, None]).sum(1)
    return q - CENTER, t, weights


def rim(part, angle):
    v, t, w = base(part, 4910)
    e = np.sort(t[:, [[0, 1], [1, 2], [2, 0]]].reshape(-1, 2), axis=1)
    edge, n = np.unique(e, axis=0, return_counts=True)
    e = edge[n == 1]
    e = e[(v[e, 1] > 1370.0).all(1)]
    # Include every actual corner of the jacket's edge. Extra shirt
    # columns divide its longer spans. No new geometry or T-junction gaps.
    side = np.sign(angle[0])
    r = v[np.unique(e)]
    theta = np.arctan2(r[:, 0], -r[:, 2]) * side
    knots = np.r_[
        abs(angle).min(), np.sort(theta[(theta > 0.001) & (theta < abs(angle).max())]), abs(angle).max()
    ]
    x = np.rint(19.0 * knots / knots[-1])
    if np.any(np.diff(x) <= 0.0):
        raise ValueError("R02 neckline correspondence")
    angle = side * np.interp(19.0 * abs(angle) / knots[-1], x, knots)
    d = np.c_[np.sin(angle), np.zeros(len(angle)), -np.cos(angle)]
    dx = v[e[:, 1]] - v[e[:, 0]]
    normal = d[:, [2, 1, 0]] * [1, 0, -1]
    k = -(normal @ v[e[:, 0]].T) / (normal @ dx.T + 1.0e-30)
    match = (k >= 0.0) & (k <= 1.0) & ((d @ v[e[:, 0]].T) > 0.0)
    if not match.any(1).all():
        raise ValueError("missing jacket arc")
    j = np.argmax(match, axis=1)
    a, b = e[j].T
    k = k[np.arange(len(j)), j, None]
    return v[a] + k * (v[b] - v[a]), w[a] + k * (w[b] - w[a])


def throat(part, angle, y):
    v, t, w = base(part, 7176)
    t = t[v[t, 1].min(1) < 1480.0]
    a, b, c = v[t].transpose(1, 0, 2)
    n = np.cross(b - a, c - a)
    p = np.c_[np.zeros_like(y), y, np.zeros_like(y)]
    d = np.c_[np.sin(angle), np.zeros_like(y), -np.cos(angle)]
    h = ((n * a).sum(1) - p @ n.T) / (d @ n.T + 1.0e-30)
    hit = p[:, None, :] + h[:, :, None] * d[:, None, :]
    v0 = hit - a
    nn = np.maximum(1.0e-30, np.sum(n * n, axis=1))
    u = np.sum(np.cross(v0, c - a) * n, axis=2) / nn
    s = np.sum(np.cross(b - a, v0) * n, axis=2) / nn
    bar = np.stack((1.0 - u - s, u, s), axis=-1)
    mask = (bar.min(2) >= -1.0e-8) & (h > 0.0)
    if not mask.any(1).all():
        raise ValueError("missing neck arc")
    j = np.argmin(np.where(mask, h, 1.0e4), axis=1)
    ij = (np.arange(len(j)), j)
    weight = np.einsum("ij,ijk->ik", bar[ij], w[t[j]])
    return hit[ij], weight


def neckband(part):
    from scipy.spatial import cKDTree

    v = part["POSITION"].astype(float) * 1000.0
    q, t, inv = weld(v, part["indices"], tol=0.001)
    _, g = connected_components(adjacency(t, len(q)))
    jacket = np.bincount(g)[g] == 4910
    tri = t[jacket[t].all(1)]
    e = np.sort(tri[:, [[0, 1], [1, 2], [2, 0]]].reshape(-1, 2), axis=1)
    edge, n = np.unique(e, axis=0, return_counts=True)
    ids = np.unique(edge[n == 1])
    lip = q[ids[q[ids, 1] > 1370]]
    d = cKDTree(lip).query(v)[0]
    blend = ease((27.0 - d) / 19.0) * ease((30.0 - v[:, 2]) / 19.0)
    mask = jacket[inv] & (blend > 0.0)
    j = part["JOINTS_0"][mask]
    w = part["WEIGHTS_0"][mask]
    anchor = 0.68 * (j == 2) + 0.32 * (j == 3)
    if not np.allclose(anchor.sum(1), 1.0):
        raise ValueError("R02 neckband joints")
    part["WEIGHTS_0"][mask] = w + (anchor - w) * blend[mask, None]


def leaf(actor, part, sign, f, b):
    a = (1.77 * f + 0.00004) * sign
    d = np.c_[np.sin(a), np.zeros_like(f), -np.cos(a)]
    base, w = rim(actor.by_name("R02_casualsuit"), a)
    height = (
        1415.0 + 47.0 * ease((f + 0.06) / 0.91) + 2.5 * np.sin(f * np.pi) + 7.0 * bell(f, 0.17, 0.114)
    )
    upper, t = throat(part, a, height)
    bottom = base - 0.095 * d
    bottom[:, 1] -= 0.062
    top = upper + (1.10 + 2.1 * (sign > 0) * bell(f, 0.46, 0.157))[:, None] * d
    q = bottom * (1.0 - b[:, None]) + top * b[:, None]
    q += (0.5 + 1.55 * bell(f, 0.19, 0.09))[:, None] * np.sin(np.pi * b[:, None]) * d
    return CENTER + q, w + (t - w) * ease(b)[:, None]


def bind(part, selected, dense):
    joint = part["JOINTS_0"][selected]
    weight = np.take_along_axis(dense, joint, axis=1)
    if np.min(weight.sum(1)) < 0.55:
        raise ValueError("R02 missing shirt influence")
    part["WEIGHTS_0"][selected] = weight / np.maximum(1.0e-6, weight.sum(1, keepdims=True))
