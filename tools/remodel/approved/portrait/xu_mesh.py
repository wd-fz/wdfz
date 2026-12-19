"""R04. Decode island boundaries and split loops without changing the index buffers."""

import numpy as np
from meshutil import adjacency, weld
from scipy.sparse.csgraph import connected_components


def pieces(actor):
    for p in actor.parts:
        mat = p["material"]
        sizes = {
            "Skin": {7612: "bob", 7540: "bob", 7018: "head", 1689: "hand", 576: "sweep"},
            "R04_casualsuit": {
                1440: "sleeve",
                1248: "skirt",
                3200: "pullover",
                2044: "legs",
                717: "oxford",
                512: "collar",
            },
            "R04_Headphones": {1440: "can", 1001: "loop"},
            "high-poly": {276: "eyes"},
        }
        if mat not in sizes:
            continue
        v, t, b = weld(p["POSITION"].astype(float) * 1000.0, p["indices"], 0.001)
        n, g = connected_components(adjacency(t, len(v)))
        counts = np.bincount(g)
        for i in range(n):
            mask = g == i
            q = v[mask]
            cnt = len(q)
            name = sizes[mat].get(cnt, "id" + str(cnt))
            if np.count_nonzero(counts == cnt) > 1:
                name += "R" if q[:, 0].mean() > 0 else "L"
            triangles = (np.cumsum(mask) - 1)[t[mask[t].all(1)]]
            r = mask[b]
            back = (np.cumsum(mask) - 1)[b[r]]
            w = np.zeros((cnt, len(actor.doc["skins"][0]["joints"])))
            w[back] = np.sum(
                p["WEIGHTS_0"][r][:, :, None] * np.eye(w.shape[1])[p["JOINTS_0"][r]], axis=1
            )
            yield name, p, r, back, q, triangles, w


def chart(t, cols):
    t = t.reshape(2, -1, cols, 3)
    r = t.shape[1]
    idx = np.arange((r + 1) * (cols + 1)).reshape(r + 1, cols + 1)
    a, b, c, d = idx[:-1, :-1], idx[:-1, 1:], idx[1:, :-1], idx[1:, 1:]
    return np.array([np.stack((a, b, c), -1), np.stack((b, d, c), -1)]).reshape(-1, 3)


def panels(a):
    for n, p, mask, b, v, t, w in pieces(a):
        if n not in ("bob", "sweepL", "sweepR"):
            continue
        COL = 108 if n == "bob" else 16
        raw = p["indices"]
        raw = raw[mask[raw].all(1)]
        canonical = chart(t, COL)
        C = COL + 1
        R = canonical.max() // C + 1
        out = np.full(R * C, -1, dtype=int)
        out[canonical] = t
        if not (out[canonical] == t).all():
            raise ValueError("R04 chart correspondence")
        P = v[out].reshape(R, C, 3)
        yield n, p, raw, canonical, out.reshape(R, C), P


def wrapped(t, cols):
    rows = len(t) // (2 * cols) + 1
    i, j = np.mgrid[0 : rows - 1, 0:cols]
    a = (i * cols + j).ravel()
    b = (i * cols + (j + 1) % cols).ravel()
    return np.vstack((np.column_stack((a, b, a + cols)), np.column_stack((b, b + cols, a + cols))))


def grid(t, n, wrap=True):
    shape = wrapped(t, n) if wrap else chart(t, n - 1)
    for k in [shape, shape[:, ::-1], shape[:, [0, 2, 1]], shape[:, [1, 0, 2]]]:
        ids = np.full(k.max() + 1, -1, int)
        ids[k] = t
        if np.all(ids[k] == t):
            return ids.reshape(-1, n)
    raise ValueError(n)


def grids(actor):
    for n, p, r, b, v, t, w in pieces(actor):
        c = dict(
            collar=64, pullover=64, skirt=None, canL=48, canR=48, loop=11, sleeveL=32, sleeveR=32
        ).get(n)
        if c is None:
            continue
        ids = grid(t, c, n != "collar")
        yield n, p, r, b, v, t, w, ids, v[ids]


def rings(v, t):
    from meshutil import adjacency
    from portrait.crew import boundaries

    e = boundaries(t)
    A = adjacency(t, len(v))
    k = e[v[e, 1] > 1000.0]
    seen = np.zeros(len(v), bool)
    rows = []
    for i in range(13):
        phi = np.arctan2(v[k, 0], -v[k, 2] - 23.0)
        rows.append(k[np.argsort((phi + 1e-4) % (np.pi * 2))])
        seen[k] = True
        k = np.where((np.asarray(A[k].sum(0)).ravel() > 0) & ~seen)[0]
    return np.array(rows)
