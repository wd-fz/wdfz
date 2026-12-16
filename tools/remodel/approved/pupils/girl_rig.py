"""Bind the neck and collar to the same moving seam."""

import numpy as np
from finish_mesh import ease
from meshutil import adjacency, vertex_normals
from portrait.crew import boundaries
from portrait.sportswear import prune, rig, surface

from .parts import piece


def neck_bind(a):
    for key, mat, N in [
        ("head", "Skin", 6616),
        ("jacket", "R05_casualsuit", 4910),
        ("lapel", "R05_casualsuit", 2016),
        ("band", "R05_Jersey", None),
    ]:
        p, v, t, r, b = piece(a, mat, N)
        if key in ["head", "jacket"]:
            boundary = boundaries(t)
            boundary = boundary[(v[boundary, 1] > 1350) & (v[boundary, 1] < 1464)]
        W = np.zeros((len(v), 23))
        W[b] = (np.eye(23)[p["JOINTS_0"][r]] * p["WEIGHTS_0"][r][:, :, None]).sum(1)
        x, y, z = v.T
        w = np.zeros_like(W)
        w[:, 2] = 0.59
        w[:, 3] = 0.41
        mix = np.ones(len(v))
        if key == "head":
            from scipy.sparse.csgraph import dijkstra

            A = adjacency(t, len(v))
            j, k = A.nonzero()
            A.data = np.linalg.norm(v[j] - v[k], axis=1)
            d = dijkstra(A, indices=boundary, min_only=True)
            cos = -(z + 36.0) / np.hypot(z + 36.0, x)
            start = 1432.0 - cos * 25.0
            height = 78.0
            u = 0.75 * np.clip(
                (y - start - 0.45 * (z + 72.0)) / (height + 3.0 * (1.0 - cos)), 0.0, 1.0
            ) + 0.25 * np.clip(d / height, 0.0, 1.0)
            head = 0.34 * u + 0.66 * ease(u)
            rim = boundaries(t)
            mouthdist = dijkstra(A, indices=rim[v[rim, 1] > 1464], min_only=True)
            head = 1.0 - (1.0 - head) * ease((mouthdist - 22.0) / 32.0)
            cheek = (
                ease((y - 1451.0) / 29.0) * ease((-z - 68.0) / 19.0) * ease((abs(x) - 11.0) / 17.0)
            )
            head += (1.0 - head) * cheek
            head[boundary] = 0.0
            w *= 1.0 - head[:, None]
            w[:, 4] = head
            mix[boundary] = 1.0
        if key == "jacket":
            mix = ease((135.0 - abs(x)) / 72.0) * ease((y - 1298.0) / 67.0)
            mix[boundary] = 1.0
        w = prune(W + (w - W) * mix[:, None])
        rig(p, r, w[b])
        if key == "band":
            surface(p, r, vertex_normals(v, t)[b], np.ones(len(b)))


def fingers(v, t, w, k):
    from scipy.sparse.csgraph import connected_components

    x, y, z = v.T
    q = v.copy()
    A = adjacency(t, len(v))
    D = A.sum(1).A
    f = np.where(y < -65.0)[0]
    n, g = connected_components(A[f][:, f])
    thumb = np.zeros(len(y))
    thumb[f[g == np.argsort(-np.bincount(g))[1]]] = 1.0
    for i in range(11):
        thumb = 0.53 * thumb + 0.47 * (A @ thumb) / D[:, 0]
    # Uncurl and lengthen each phalanx to a relaxed arc.
    base = ease((-y - 17.0) / 75.0)
    q[:, 0] -= 2.83 * ease((y + 106.0) / 58.0)
    q[:, 0] -= base * (2.9 + 0.13 * (x - 12.0))
    q[:, 0] += thumb * 4.25
    q[:, 1] -= thumb * 5.0
    q[:, 2] += base * (-0.066 * z - 1.2) + thumb * 4.0
    ix = np.where(y < -101.0)[0]
    n, g = connected_components(A[ix][:, ix])
    digits = sorted(
        [ix[g == l] for l in range(n) if (g == l).sum() > 10], key=lambda i: z[i].mean()
    )
    assert len(digits) == 4
    for i, j in enumerate(digits):
        tip = ease((-y[j] - 101.0) / [29.0, 37.0, 31.0, 16.0][i])
        q[j, 2] += [4.9, 0.92, -1.84, -4.96][i] * tip
        q[j, 1] -= [5.9, 1.8, 4.1, 6.0][i] * tip
        q[j, 0] += [-0.6, -1.25, 0.53, 1.1][i] * tip
    for i in range(5):
        q += 0.32 * (A @ (q - v) / D - (q - v))
    amt = ease((-y - 57.0) / 65.0) * (1.0 - thumb)
    w[:, k] += w[:, k + 1] - amt
    w[:, k + 1] = amt
    return q


def contour(q, t):
    from finish_mesh import bell, ease, unit
    from meshutil import adjacency
    from scipy.sparse import diags

    # Soften the narrow highlight at the outer roll of the ear and raised wing.
    # Use two supports so the hollow ear and the fold of the snarl remain legible.
    x, y, z = q.T
    ear = (
        ease((abs(x) - 53.0) / 12.0)
        * ease((1598.0 - y) / 16.0)
        * ease((y - 1522.0) / 15.0)
        * ease((z + 80.0) / 18.0)
        * ease((-z - 8.0) / 18.0)
    )
    nose = bell(x, -17.5, 10.6) * bell(y, 1531.0, 10.6) * ease((-z - 118.0) / 8.2)
    base = vertex_normals(q, t)
    H = adjacency(t, len(q))
    H = diags(1.0 / np.maximum(H.sum(1).A1, 1.0)) @ H
    proxy = base.copy()
    for _ in range(8):
        proxy = 0.27 * proxy + 0.73 * (H @ proxy)
    side = unit(np.column_stack([np.sign(x), 0.019 * (y - 1550.0), 0.011 * (z + 37.0)]))
    front = unit(np.column_stack([0.029 * (x + 2.0), 0.014 * (y - 1517.0), -np.ones(len(x))]))
    n = unit(proxy * 0.65 + 0.35 * base)
    alt = unit(n + (side - n) * ear[:, None] * 0.47 + (front - n) * nose[:, None] * 0.65)
    amount = np.clip(ear * 0.92 + nose * 1.36, 0.0, 0.98)
    folded = (base * alt).sum(1)
    amount *= 0.47 + 0.53 * ease((folded + 0.27) / 0.5)
    # Bound the normal turn at tight creases. The area-weighted direction
    # at each face must stay in the same hemisphere as its winding.
    influence = np.minimum(amount, 0.648 / np.maximum(1.0e-8, np.linalg.norm(alt - base, axis=1)))
    x0, x1, x2 = q[t].transpose(1, 0, 2)
    normal = unit(np.cross(x1 - x0, x2 - x0))
    for _ in range(21):
        n = unit(base + (alt - base) * influence[:, None])
        dot = (unit(n[t].mean(1)) * normal).sum(1)
        bad = dot < 0.247
        if not bad.any():
            return n
        influence[np.unique(t[bad])] *= 0.78
    raise ValueError("crease normal diverged from geometry")
