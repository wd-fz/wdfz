"""Fit smooth convex corneas into the actual orbital pockets under the lids."""

import numpy as np
from mathutils import Vector
from meshutil import adjacency
from scipy.sparse.csgraph import connected_components

from .shape import avg, bell, bvh, delivered, normal, unit


def direct(q, t, c):
    x = q - c
    # Map convex cornea to a uniform dome and unfold the small inverted tufts.
    w = x.copy()
    w[:, 1] *= 0.75
    u = unit(w)
    A = avg(t, len(u))
    for i in range(100):
        badq = (normal(u, t) * unit(u[t].mean(1))).sum(1)
        bad = badq < 0.38
        if not bad.any() and i >= 10:
            break
        wt = np.zeros(len(u))
        wt[t[bad]] = 1.0
        for _ in range(2):
            wt = np.maximum(wt, 0.63 * (A @ wt) + 0.37 * wt)
        u = unit(u + (0.64 * wt[:, None] + (0.28 if i < 10 else 0.0)) * (A @ u - u))
    if bad.any():
        raise ValueError("folded cornea")
    return u


def fit_dome(v, t, c, u, s, rad):
    h = bvh(v, t)

    def depth(d):
        value = h.ray_cast(Vector(c), Vector(d), 50.0)[3]
        return value if value is not None else 100.0

    cap = np.array([depth(d) for d in u]) - 0.23
    A = avg(s, len(u))
    wanted = rad + 0.86 * bell(u[:, 2], -1.0, 0.113)
    # Inscribe a smooth front. A rounded cone above every limited sample
    # constrains the depth slope even across the irregular innermost ring.
    curve = (np.sqrt(np.sum((u[:, None, :] - u[None, :, :]) ** 2, 2) + 0.026**2) - 0.026) * 4.8

    def smooth(limit):
        from scipy.special import logsumexp

        return np.minimum(wanted, -0.087 * logsumexp(-(curve + limit[None, :]) / 0.087, axis=1))

    r = smooth(cap)
    for k in range(45):
        q = c + u * r[:, None]
        eye = bvh(q, s)
        hit = eye.overlap(h)
        if not hit:
            break
        w = np.zeros(len(r))
        w[s[np.array(hit)[:, 0]]] = 0.29
        for j in range(3):
            w = np.maximum(w, 0.65 * (A @ w))
        cap = np.minimum(cap, r + 0.2 - 1.65 * w)
        r = smooth(cap)
    if hit or ((normal(q, s) * unit(q[s].mean(1) - c)).sum(1) < 0.63).any():
        raise ValueError("ocular clearance")
    return delivered(q)


def set_eyes(v, t, o, f, centres, shift, rad):
    from .shape import improve

    o = o.copy()
    _, g = connected_components(adjacency(f, len(o)))
    for i in range(2):
        m = g == i
        s = (np.cumsum(m) - 1)[f[m[f].all(1)]]
        c = np.array(centres[i])
        u = direct(o[m], s, c)
        c += shift
        q = fit_dome(v, t, c, u, s, rad)
        # Spread samples along the new cornea rather than leaving large old
        # UV polygons crushed into the tiny strip next to the lower lid.
        for _ in range(6):
            target = improve(o[m], s, q.copy(), 0.219)
            u = unit(target - c)
            if np.max(np.linalg.norm(target - q, axis=1)) < 1.0e-4:
                break
            q = fit_dome(v, t, c, u, s, rad)
        o[m] = q
    return o
