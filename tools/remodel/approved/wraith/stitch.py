"""Preserve hard UV cuts while welding seam normals and skin weights."""

import numpy as np
from meshutil import adjacency, vertex_normals, weld

from . import bind, chart, coat, trouser


def island(q, x0, x1, y0, y1):
    # Allocate vertical texel spans by cloth distance, including returns.
    d = np.r_[0.0, np.linalg.norm(np.diff(q, axis=0), axis=2).mean(1).cumsum()]
    u = np.linspace(x0, x1, q.shape[1])
    v = y0 + (y1 - y0) * d / d[-1]
    return np.stack(np.meshgrid(u, v), axis=-1).reshape(-1, 2) / [2048.0, 1024.0]


def joinery(panels):
    # Both UV copies of an armhole follow one smooth curve across
    # the clavicle. Relax only the set-in sleeve and its seam allowance.
    from pupils.shape import ease
    from scipy.sparse import coo_matrix

    v = np.vstack([s for s, t in panels])
    t = np.vstack(
        [f + n for n, (_, f) in zip(np.cumsum([0] + [len(p) for p, _ in panels[:-1]]), panels)]
    )
    q, f, b = weld(v, t, 0.0002)
    x, y, z = q.T
    scale = (
        ease((abs(x) - 104.0) / 48.0)
        * ease((260.0 - abs(x)) / 74.0)
        * ease((y - 1260.0) / 65.0)
        * ease((1540.0 - y) / 30.0)
    )
    scale *= ease((98.0 - abs(z)) / 41.0)
    i, j = adjacency(f, len(q)).nonzero()
    lens = np.linalg.norm(q[i] - q[j], axis=1)
    weights = coo_matrix((1.0 / np.maximum(lens, 2.0), (i, j)), shape=(len(q), len(q))).tocsr()
    total = np.asarray(weights.sum(axis=1)).reshape(-1, 1)
    w = q.copy()
    for _ in range(15):
        near = (weights @ w) / np.maximum(total, 1.0e-10)
        w += (near - w) * (0.59 * scale[:, None])
    # Add ease across the upper arm. The underside stays clear in motion.
    w[:, 2] += 7.0 * np.tanh((z + 3.0) / 35.0) * scale
    w[:, 0] -= np.sign(x) * 16.0 * ease((abs(x) - 164.0) / 111.0) * ease((1540.0 - y) / 191.0)
    i = 0
    for p, _ in panels:
        p[:] = w[b[i : i + len(p)]]
        i += len(p)


def pieces():
    q, t, edges = coat.shell()
    uv = island(q, 7.0, 1091.0, 6.0, 1017.0)
    v, t = coat.vent(q, t)
    uv = np.vstack([uv, uv.reshape(*q.shape[:2], 2)[36:, 34]])
    sleeves = [coat.sleeve(v[edge], side) for edge, side in zip(edges, [1, -1])]
    joinery([(v, t)] + [(s.reshape(-1, 3), f) for s, f in sleeves])
    yield v, t, uv, *bind.trunk(v)
    for (s, f), side, l in zip(sleeves, [1, -1], [1103.0, 1574.0]):
        yield s.reshape(-1, 3), f, island(s, l, l + 458.0, 7.0, 488.0), *bind.arm(s, side)
    for side, x in [(1, 1103.0), (-1, 1386.0)]:
        s, f = trouser.leg(side)
        w = s.reshape(-1, 3)
        yield w, f, island(s, x, x + 267.0, 502.0, 1016.0), *trouser.weights(w, side)


def join(p, items):
    V = []
    T = []
    U = []
    J = []
    W = []
    for v, f, uv, idx, weights in items:
        T.append(f + sum(map(len, V)))
        V.append(v)
        U.append(uv)
        J.append(idx)
        W.append(weights)
    v = np.vstack(V)
    sel, faces = np.unique(np.vstack(T), return_inverse=True)
    t = faces.reshape(-1, 3)
    u, g, b = weld(v[sel], t, tol=0.0002)
    normals = vertex_normals(u, g)[b]
    chart.install(p, v[sel], t, np.vstack(U)[sel], normals)
    p["JOINTS_0"] = np.vstack(J)[sel]
    p["WEIGHTS_0"] = np.vstack(W)[sel]
    return sel
