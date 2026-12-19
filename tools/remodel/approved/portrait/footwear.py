"""R03. Seat the canvas shoes, socks and trouser hems in one ankle frame.
Lengths in millimetres. Preserve the raised toe and expose the lacing.
"""

import numpy as np

from finish_mesh import ease
from meshutil import vertex_normals

from .condition import constrain
from .sportswear import partslist, prune, rig, surface


def layers(a):
    p, v, t, u, f, b, l = partslist(a, "R03_casualsuit")
    if np.bincount(l).tolist() != [5148, 3485, 653, 144, 653, 144]:
        raise ValueError("R03 shoe layout")
    for i in [1, 2, 3, 4, 5]:
        mask = l == i
        reg = mask[b]
        back = (np.cumsum(mask) - 1)[b[reg]]
        w = np.zeros((mask.sum(), 23))
        w[back[:, None], p["JOINTS_0"][reg]] = p["WEIGHTS_0"][reg]
        tri = (np.cumsum(mask) - 1)[f[mask[f].all(1)]]
        yield i, p, reg, back, u[mask], tri, w


def fit(a, rise=30.0, depth=6.0, width=5.5, heel=1.0, weight=0.64, thick=0.83):
    for i, p, s, b, v, t, w in layers(a):
        x, y, z = v.T
        right = x > 0.0
        x0 = np.where(right, 95.0, -96.0)
        y0 = np.where(right, 74.0, 92.0)
        z0 = np.where(right, 29.0, -15.0)
        u = x - x0
        h = y - y0
        d = z - z0
        q = v.copy()
        if i == 1:
            # bridge the laces and let the back of the trouser skim the heel
            m = ease((148.0 - h) / 140.0)
            q[:, 0] += m * (width * u / 57.0 + np.where(right, 3.0, 0.2))
            q[:, 2] += m * (depth * d / 66.0 + np.where(right, -0.5, 2.1))
            q[:, 1] += m * (rise * ease((14.0 - d) / 70.0) + heel * ease((d + 6.0) / 54.0))
            q[:, 2] += right * ease((d + 6.0) / 50.0) * m * ease((-u - 5.0) / 17.0) * 19.0
            q[:, 0] -= right * ease((d + 12.0) / 47.0) * m * ease((-u - 7.0) / 20.0) * 4.8
        elif i in [2, 4]:
            # Establish a coplanar forefoot pad and heel while retaining
            # a toe spring. Blend out around the lacing arch and shoe rim.
            m = np.ones(len(v))
            level = np.where(right, 0.152, 0.178) * np.maximum(0.0, d + 120.0)
            pad = level * ease((d + 122.0) / 64.0)
            lift = np.where(right, 3.63, 2.1) + 6.4 * ease((-d - 131.0) / 44.0)
            drop = lift - pad
            drop += np.where(right, -0.21, 0.55) - np.where(right, 1.24, 0.86) * ease((d + 44.0) / 52.0)
            q[:, 1] += drop * ease((y0 + 43.0 - y) / 81.0)
        else:
            m = np.ones(len(v))
            q[:, 0] = x0 + u * thick
            q[:, 2] = z0 + d * thick + np.where(right, -38.0, -3.0) * ease((h - 9.0) / 114.0)
        constrain(v, t, q, min_area=0.09, min_cos=0.15, verbose=False)
        # Common ankle motion across shoe rim, sock and trouser cuff
        turn = weight * ease((161.0 - (q[:, 1] - y0)) / 123.0)
        if i in (2, 4):
            turn = 1.0 - (1.0 - turn) * ease((q[:, 1] - 26.0) / 48.0)
        toe = ease((-d - 50.0) / 97.0) if i in [2, 4] else np.zeros(len(q))
        weights = np.zeros_like(w)
        for j, on in [(11, right), (20, ~right)]:
            weights[:, j] = on * (1.0 - turn) * (1.0 - toe)
            weights[:, j + 1] = on * turn * (1.0 - toe)
            weights[:, j + 2] = on * toe
        active = ease((229.0 - h) / 45.0) if i == 1 else np.ones(len(v))
        weights = prune(w + active[:, None] * (weights - w))
        use = active[b] > 0.0
        mask = s.copy()
        mask[s] = use
        back = b[use]
        rig(p, mask, weights[back])
        p["POSITION"][mask] = q[back] * 0.001
        surface(p, mask, vertex_normals(q, t)[back], ease(2.0 * m[back]))
