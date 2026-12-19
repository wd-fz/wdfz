"""Split wisps around the brow, a low tie and a wet, slightly kinked tail."""

import numpy as np
from echo import fringe, sweep, tail
from pupils.shape import bell, ease
from wraith import locks


def slips(paths):
    out = []
    for i, (w, *rail) in enumerate(paths):
        q = np.array(rail, float)
        side = np.sign(q[-1, 0])
        x, y, z = q.T
        drop = ease((115.0 - y) / 60.0)
        inside = ease((54.0 - abs(x)) / 31.0)
        near = ease((-z - 53.0) / 35.0)
        # Keep the middle clear. The longer locks turn in again below
        # the outer corner and spread by the side of the chin.
        x += side * drop * (14.46 * inside + 4.61 * bell(y, 38.0, 33.0) - 0.84)
        x -= side * drop * (5.98 * ease((24.0 - y) / 44.0) + 0.74 * np.sin(i * 2.17))
        z += drop * near * (5.46 + 4.42 * inside)
        y -= drop * (11.6 + 6.88 * np.sin(i * 2.31) + 6.77 * inside)
        out.append((w * 0.83, *q.tolist()))
    return out


def pieces(top, v, t, features):
    fore = slips(fringe.FORE)
    loose = slips(fringe.LOOSE)
    bangs = fringe.sweep_bangs(top, v, t, features, fore, loose)
    layers = locks.layers(
        top,
        features + bangs,
        v,
        t,
        sweep.guides(top),
        81164,
        (32, 52, 84, 61),
        (0.93, 0.96, 0.91, 0.91),
        sweep.flow,
    )
    return bangs + layers


def knot(p):
    q = p.copy()
    x, y, z = q.T
    low = ease((z - 24.0) / 84.0)
    y -= 44.61 * low
    return q


def settle(top):
    from meshutil import weld
    from pupils.shape import improve

    q, t, uv = top
    v, f, idx = weld(knot(q), t, tol=0.0001)
    v = improve(v, f, v.copy(), 0.24)
    return v[idx], t, uv


def gather(fall):
    q, t, u, n = tail.finish(fall, False)
    q[:, 1] -= 44.61
    return q, t, u, n
