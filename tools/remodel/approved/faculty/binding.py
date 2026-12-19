"""Support the moving jaw and sleeves, matching all 40 collar joints."""

import numpy as np
from pupils.shape import avg, bell, ease, unit

from .topology import angle, loops, order, seam


def skull(p, r, b, q):
    x, y, z = q[b].T
    blend = ease((y - 1496.0) / 32.0)
    w = p["WEIGHTS_0"][r].copy()
    j = p["JOINTS_0"][r].copy()
    m = blend > 0.0
    if ((j == 4).sum(1)[m] != 1).any():
        raise ValueError("Head weight absent")
    w[m] *= 1.0 - blend[m, None]
    w[m] += (j[m] == 4) * blend[m, None]
    p["WEIGHTS_0"][r] = w


def bind(p, r, b, q, t, stitch, is_coat):
    level = order(q, t, stitch)
    u = ease((9.0 - level) / 5.0) if is_coat else (q[:, 1] < 1555.0).astype(float)
    x, y, z = q.T
    a = np.abs(np.degrees(angle(q)))
    shoulder = 0.139 * bell(a, 70.0, 45.0) * ease(a / 23.0)
    skull = 0.037 - 0.032 * ease((a - 85.0) / 63.0)
    neck = 0.287 + 0.322 * np.sin(np.deg2rad(a)) ** 2
    mask = u[b] > 0.0
    work = np.flatnonzero(r)[mask]
    ids = b[mask]
    new = np.zeros((len(ids), 23))
    new[np.arange(len(ids)), np.where(x[ids] > 0, 5, 14)] = shoulder[ids]
    new[:, 4] = skull[ids]
    new[:, 3] = neck[ids]
    new[:, 2] = 1.0 - new.sum(1)
    if not is_coat:
        start = seam(angle(q))[0]
        end = 1515.0 + 21.0 * ease((a - 14.0) / 70.0) + 12.0 * ease((a - 82.0) / 60.0)
        along = np.clip((y - start) / (end - start), 0.0, 1.0)
        along[stitch] = 0.0
        A = avg(t, len(q))
        along += 0.12 * (A @ along - along)
        along[stitch] = 0.0
        rear = ease((a - 104.0) / 61.0)
        alpha = np.minimum(1.0, along * (1.06 - 0.051 * rear)) * (
            1.0 - 0.6 * (1.0 - rear) * (1.0 - ease((level - 0.84) / 2.32))
        )
        tilt = alpha + (0.74 - 0.63 * rear) * (ease(alpha) - alpha)
        give = 0.59 * ease(alpha) + 0.41 * alpha
        new[:, 3] += new[:, 2] * give[ids] * 0.65
        new[:, 2] *= 1.0 - 0.65 * give[ids]
        new *= 1.0 - tilt[ids, None]
        new[:, 4] += tilt[ids]
    w = np.zeros_like(new)
    w[np.arange(len(w))[:, None], p["JOINTS_0"][work]] = p["WEIGHTS_0"][work]
    w += u[ids, None] * (new - w)
    keep = np.argsort(-w, axis=1, kind="stable")[:, :4]
    values = np.take_along_axis(w, keep, axis=1)
    p["JOINTS_0"][work] = keep
    p["WEIGHTS_0"][work] = values / values.sum(1, keepdims=True)


def shroud(p, v, t, r, b):
    f = np.flatnonzero(r)
    i = f[np.unique(b, return_index=True)[1]]
    w = np.zeros((len(v), 23))
    w[np.arange(len(v))[:, None], p["JOINTS_0"][i]] = p["WEIGHTS_0"][i]
    k = order(v, t, np.hstack([a for a in loops(t) if len(a) < 32]))
    x, y, z = v.T
    A = avg(t, len(v))
    # Share the underarm transition between chest, clavicle and upper arm.
    soften = (
        ease((k - 26.0) / 7.0)
        * ease((50.0 - k) / 7.0)
        * ease((np.abs(x) - 71.0) / 46.0)
        * ease((1380.0 - y) / 60.0)
    )
    initial = w.copy()
    for _ in range(46):
        w += soften[:, None] * (0.72 * (A @ w - w) + 0.002 * (initial - w))
    # Taper each fold according to the distance from the elbow's bending axis.
    for j, hinge, side, axis in [
        (7, [214.4, 1126.0, 7.3], 1, [-0.14, -0.1, -0.98]),
        (16, [-198.8, 1121.8, 2.3], -1, [0.12, -0.1, -0.99]),
    ]:
        along = v - np.array(hinge)
        h = along @ unit(np.array([-0.16 * side, 1.0, -0.08]))
        d = along @ unit(np.array(axis))
        width = 102.0 + np.maximum(0.0, d) * 2.45
        u = (
            ease((h + 188.0) / 53.0)
            * ease((163.0 - h) / 38.0)
            * ease((35.0 - k) / 3.0)
            * ease((k - 10.0) / 5.0)
            * (side * x > 0.0)
        )
        portion = ease(0.5 - h / width)
        w *= 1.0 - u[:, None]
        w[:, j] += u * portion
        w[:, j - 1] += u * (1.0 - portion)
    mask = (np.abs(w - initial) > 0.0000005).any(1)
    keep = np.argsort(-w, axis=1, kind="stable")[:, :4]
    ww = np.take_along_axis(w, keep, axis=1)
    idx = f[mask[b]]
    i = b[mask[b]]
    p["JOINTS_0"][idx] = keep[i]
    p["WEIGHTS_0"][idx] = ww[i] / ww[i].sum(1, keepdims=True)
