"""Use the topology of the approved fit cage to mark ear and cheek regions.

Atlas generation splits the loops and the neck cut changes a triangle fan. Pair
the two graphs by refining valence signatures, then cross oriented edges to
reach the regular areas. No assumptions about vertex ordering or UV islands.
All positions are bind-space millimetres.
"""

import numpy as np
from scipy.sparse.csgraph import connected_components, dijkstra

from meshutil import adjacency, weld


def head(a, rank=0):
    m = a.by_name("Skin")
    v = m["POSITION"]
    vw, t, inv = weld(v, m["indices"])
    n, l = connected_components(adjacency(t, len(vw)))
    k = np.argsort(-np.bincount(l))[rank]
    sel = l == k
    sub = np.where(sel)[0]
    back = np.full(len(vw), -1)
    back[sub] = np.arange(len(sub))
    f = back[t]
    f = f[(f >= 0).all(1)]
    return vw[sub].astype(float) * 1000, f, back[inv]


def match(T, n, S, m):
    ad = adjacency(np.vstack([T, S + n]), n + m)
    nn = ad.sum(axis=1).A1.astype(int)
    ids = nn.copy()
    col = np.arange(len(ad.indices)) - np.repeat(ad.indptr[:-1], nn)
    row = np.repeat(np.arange(n + m), nn)
    v = np.full((n + m, nn.max() + 1), -1)
    fit = np.full(n, -1)
    for i in range(16):
        v[:, 0] = ids
        v[row, col + 1] = ids[ad.indices]
        v[:, 1:].sort(1)
        _, j = np.unique(v, axis=0, return_inverse=True)
        ids = j.ravel()
        c = np.bincount(ids[:n], minlength=ids.max() + 1)
        d = np.bincount(ids[n:], minlength=ids.max() + 1)
        idx = np.nonzero((c[ids[:n]] == 1) & (d[ids[:n]] == 1))[0]
        lk = np.zeros(len(d), int)
        lk[ids[n:]] = np.arange(m)
        fit[idx] = lk[ids[idx]]
    return fit


def extend(V, T, W, S, j):
    # Do not cross the cut under the jacket.
    def graph(t):
        e = {}
        for i in range(3):
            for u, v, w in np.roll(t, i, axis=1):
                e[(u, v)] = w
        return e

    d = graph(S)
    for r in range(30):
        idx = np.where((j[T] < 0).sum(1) == 1)[0]
        found = 0
        for f in T[idx]:
            u, v, w = np.roll(f, -np.argmin(j[f]) - 1)
            if j[w] >= 0:
                continue
            a = d.get((j[u], j[v]))
            if a is None:
                continue
            if np.linalg.norm(V[w] - W[a]) < 66:
                j[w] = a
                found += 1
        if not found:
            break
    return j


def landmarks(actor, guide):
    # R04's bob is a larger separate island on the same skin material.
    v, t, back = head(actor, int(actor.role == "xu"))
    w, s, _ = head(guide)
    j = extend(v, t, w, s, match(t, len(v), s, len(w)))
    upper = v[:, 1] > np.max(v[:, 1]) - 190.0
    if (j[upper] < 0).mean() > 0.05:
        raise ValueError("Wrong topology for " + actor.role)
    return v, t, back, w[j], j >= 0


def rim_distance(vertices, faces, anchors):
    graph = adjacency(faces, len(vertices))
    r, col = graph.nonzero()
    graph.data[:] = np.linalg.norm(vertices[r] - vertices[col], axis=1)
    return dijkstra(graph, indices=anchors, min_only=True)
