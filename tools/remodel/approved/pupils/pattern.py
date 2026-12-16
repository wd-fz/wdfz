"""Recover the 2×14×72 fold and the 5×20 shirt leaves across atlas cuts.

The signed source has irregular UV splits and a different exported vertex
order. Propagate the three front seam anchors using shared triangle edges.
"""

from collections import defaultdict, deque

import numpy as np
from meshutil import adjacency
from scipy.sparse.csgraph import shortest_path


def panels():
    A = np.arange(2016).reshape(2, 14, 72)
    x, y = A

    def sheet(p):
        a = p[:-1, :-1]
        b = p[:-1, 1:]
        c = p[1:, 1:]
        d = p[1:, :-1]
        return np.vstack(
            [
                np.stack([a, b, c], axis=-1).reshape(-1, 3),
                np.stack([a, d, c], axis=-1).reshape(-1, 3),
            ]
        )

    return np.vstack(
        [sheet(x), sheet(y), sheet(A[:, 0]), sheet(A[:, -1]), sheet(A[:, :, 0]), sheet(A[:, :, -1])]
    )


def pattern(v, t, *, girl=False):
    def collect(t):
        value = defaultdict(list)
        for row in t:
            a, b, c = row
            for i, j, k in ((a, b, c), (c, a, b), (b, c, a)):
                value[tuple(sorted([i, j]))].append(k)
        return value

    graph = collect(panels())
    actual = collect(t)
    template = np.array(
        [[-13.74, 1408.17, -92.38], [-12.98, 1408.57, -90.03], [-19.02, 1409.36, -88.31]]
    )
    if girl:
        template = np.array(
            [
                [-6.0, 1382.61, -71.161],
                [-6.0, 1383.42, -68.84],
                [-6.22, 1384.09, -67.933],
            ]
        )
    orig = np.array([0, 1008, 1009])
    ix = np.linalg.norm(v[None] - template[:, None], axis=-1).argmin(1)
    conv = np.full(2016, -1, int)
    conv[orig] = ix
    todo = deque([orig])
    while todo:
        a, b, c = todo.popleft()
        for i, j, k in ((a, b, c), (c, a, b), (b, c, a)):
            u, w = graph[tuple(sorted([i, j]))]
            n = w if u == k else u
            h, f = actual[tuple(sorted([conv[i], conv[j]]))]
            if conv[k] != h and conv[k] != f:
                raise ValueError("unexpected lapel orientation")
            z = f if h == conv[k] else h
            if conv[n] >= 0:
                if conv[n] != z:
                    raise ValueError("unexpected lapel seam")
                continue
            conv[n] = z
            todo.append([i, j, n])
    if len(np.unique(conv)) != 2016 or conv.min() != 0:
        raise ValueError("pattern")
    return conv.reshape(2, 14, 72)


def undershirt(v, t):
    from scipy.sparse import csr_matrix

    grid = adjacency(t, len(v))
    deg = grid.sum(1).A1
    edge_ids = np.sort(np.vstack([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), axis=1)
    e, k = np.unique(edge_ids, axis=0, return_counts=True)
    border = csr_matrix((np.ones((k == 1).sum()), e[k == 1].T), shape=grid.shape)
    corner = np.where(deg < 4)[0]
    panels = []
    for sign in (-1.0, 1.0):
        z = corner[v[corner, 0] * sign > 0]
        a, b = z[np.argsort(abs(v[z, 0]))[:2]]
        if v[a, 1] > v[b, 1]:
            a, b = b, a
        c, d = z[np.argsort(abs(v[z, 0]))[2:]]
        if v[c, 1] > v[d, 1]:
            c, d = d, c
        path = shortest_path(border, directed=False, indices=[a, b, c])
        bottom = np.where((path[0] + path[2]) == 19)[0]
        inside = np.where((path[0] + path[1]) == 4)[0]
        i = shortest_path(grid, directed=False, indices=bottom).min(0)
        j = shortest_path(grid, directed=False, indices=inside).min(0)
        ix = np.flatnonzero(np.isfinite(i))
        order = np.empty((5, 20), int)
        order[i[ix].astype(int), j[ix].astype(int)] = ix
        if len(np.unique(order)) != 100 or order[4, 19] != d:
            raise ValueError("front band")
        panels.append(order)
    return np.stack(panels)
