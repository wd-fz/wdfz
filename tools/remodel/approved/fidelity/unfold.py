"""Correct folded normals at the very narrow ends of X08 locks and lapels.

The mean of the three smoothed vertex normals must lie in the triangle's
forward hemisphere. Optimize the affected one-ring without removing the
thin geometry or introducing different positions on two sides of a seam.
"""

import numpy as np
from atelier.core import reshape
from meshutil import vertex_normals, weld
from pupils.shape import normal, unit
from scipy.optimize import minimize


def terms(v, t):
    u, v1, v2 = v[t].transpose(1, 0, 2)
    a, b = v1 - u, v2 - u
    return a, b, np.cross(a, b)


def norm(a):
    return np.maximum(np.linalg.norm(a, axis=1, keepdims=True), 1.0e-14)


def project(diff, n, length):
    return (diff - n * (n * diff).sum(1, keepdims=True)) / length


def solve(v, t, goal=0.09):
    first = unit(vertex_normals(v, t)[t].sum(1)) * normal(v, t)
    bad = first.sum(1) < goal
    if not bad.any():
        return v
    active = np.unique(t[bad])
    focus = np.isin(t, active).any(1)
    control = np.isin(t, np.unique(t[focus])).any(1)
    region = np.isin(t, np.unique(t[control])).any(1)
    points, seq = np.unique(t[region], return_inverse=True)
    tri = seq.reshape((-1, 3))
    base = v[points]
    targets = control[region]
    _, _, s = terms(base, tri)
    indices = np.searchsorted(points, active)
    radius = np.full(len(points), np.inf)
    for j in range(3):
        d = norm(base[tri[:, j]] - base[tri[:, j - 1]]).ravel()
        np.minimum.at(radius, tri[:, j], d)
        np.minimum.at(radius, tri[:, j - 1], d)
    scales = np.clip(radius[indices] * 0.17, 0.002, 1.0)[:, None]
    ref = s / norm(s)
    area = norm(s)

    def state(x):
        q = base.copy()
        q[indices] += x.reshape((-1, 3)) * scales
        return q

    def loss(x):
        p = state(x)
        a, b, s = terms(p, tri)
        h = norm(s)
        fn = s / h
        raw = np.zeros_like(p)
        for j in range(3):
            np.add.at(raw, tri[:, j], s)
        length = norm(raw)
        n = raw / length
        total = n[tri].sum(1)
        width = norm(total)
        direction = total / width
        cosine = (fn * direction).sum(1, keepdims=True)
        fold = (cosine - goal).clip(max=0.0) * targets[:, None]
        orient = ((s * ref).sum(1, keepdims=True) / area - 0.76).clip(max=0.0)
        change = ((fn * ref).sum(1, keepdims=True) - 0.88).clip(max=0.0)
        penalty = 0.00064
        value = (
            (fold**2).sum()
            + (orient**2).sum()
            + (change**2).sum()
            + penalty * (x * x).sum()
        )
        g = project(fold * direction + change * ref, fn, h) + orient * ref / area
        one = project(fold * fn, direction, width)
        gn = np.zeros_like(p)
        for j in range(3):
            np.add.at(gn, tri[:, j], one)
        g += project(gn, n, length)[tri].sum(1)
        da, db = np.cross(b, g), np.cross(g, a)
        grad = np.zeros_like(p)
        for j, w in enumerate((-da - db, da, db)):
            np.add.at(grad, tri[:, j], w)
        return value, 2.0 * ((grad[indices] * scales).ravel() + penalty * x)

    fit = minimize(
        loss,
        np.zeros(3 * len(indices)),
        jac=True,
        method="L-BFGS-B",
        options={"maxiter": 280, "ftol": 2.0e-13},
    )
    result = v.copy()
    result[points] = state(fit.x)
    return result


def repair(p):
    v = p["POSITION"].astype(float) * 1000.0
    q, f, b = weld(v, p["indices"], 0.0001)
    target = solve(q, f)
    if target is q:
        return
    changed = (target != q).any(1)
    reshape(p, target[b], 0.34)
    q[b] = p["POSITION"].astype(float) * 1000.0
    n = vertex_normals(q, f)
    if (unit(n[f].sum(1)) * normal(q, f)).sum(1).min() <= 0.0:
        raise ValueError("Remaining fold in " + p["material"])
    # Respect authored smoothing except in the repaired rings.
    selected = np.unique(f[changed[f].any(1)])
    ok = np.isin(b, selected)
    p["NORMAL"][ok] = n[b[ok]]


def blended(p):
    """Only blend authored normals at distressed folds of the eye contour."""
    x = p["POSITION"].astype(float) * 1000.0
    t = p["indices"].astype(int)
    q, f, b = weld(x, t, 0.0001)
    smooth = vertex_normals(q, f)[b]
    n = p["NORMAL"].astype(float)
    faces = normal(q, f)
    amount = np.zeros(len(x))
    for _ in range(15):
        blended = unit(n + (smooth - n) * amount[:, None])
        bad = (unit(blended[t].sum(1)) * faces).sum(1) < 0.027
        if not bad.any():
            p["NORMAL"][:] = blended
            return
        sel = np.unique(f[bad])
        amount[np.isin(b, sel)] += 0.065
    raise ValueError("Eye junction normal " + p["material"])
