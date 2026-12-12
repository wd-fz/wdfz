"""Clean cut of the template's bust under the clothes, and a neck that moves with the collar.

The template head carries a bust that the new clothes cover. Dropping whole triangles left a
ragged edge whose teeth stuck out of the collar once the skeleton moved; here the mesh is cut
along a smooth level set instead, and the neck inside the collar takes the collar's skin weights.
"""
import numpy as np
from scipy.spatial import cKDTree


def clip_mesh(V, T, W, f):
    """Keep where f <= 0. Triangles crossing f = 0 are split on their edges (V and W interpolated)."""
    inside = (f <= 0).tolist()          # plain bools: numpy bools would add as logical or
    newV, newW, cache = [], [], {}
    n0 = len(V)

    def cut(i, j):                       # i inside, j outside
        key = (min(i, j), max(i, j))
        if key not in cache:
            t = f[i] / (f[i] - f[j])
            newV.append(V[i] + t * (V[j] - V[i])); newW.append(W[i] + t * (W[j] - W[i]))
            cache[key] = n0 + len(newV) - 1
        return cache[key]

    out = []
    for a, b, c in T:
        k = int(inside[a]) + int(inside[b]) + int(inside[c])
        if k == 3:
            out.append((a, b, c)); continue
        if k == 0:
            continue
        # rotate so the odd one out comes first, keeping the winding
        tri = (a, b, c)
        flags = (inside[a], inside[b], inside[c])
        odd = flags.index(True) if k == 1 else flags.index(False)
        p, q, r = tri[odd], tri[(odd + 1) % 3], tri[(odd + 2) % 3]
        if k == 1:                       # p inside: one small triangle
            out.append((p, cut(p, q), cut(p, r)))
        else:                            # p outside: a quad
            pq, pr = cut(q, p), cut(r, p)
            out.append((pq, q, r)); out.append((pq, r, pr))
    V2 = np.vstack([V, np.array(newV).reshape(-1, 3)])
    W2 = np.vstack([W, np.array(newW).reshape(-1, W.shape[1])])
    T2 = np.array(out, int)
    used = np.unique(T2)
    remap = -np.ones(len(V2), int); remap[used] = np.arange(len(used))
    return V2[used], remap[T2], W2[used]


def follow_collar(V, W, collar_P, collar_W, inner, centre, rings, clearance=0.006, band=0.012):
    """Neck vertices inside the collar take the collar's weights (blended over +-band around its
    top edge) and are kept `clearance` inside its inner face, so the two move as one."""
    Pi = collar_P[inner]; Wi = collar_W[inner]
    n = len(Pi) // rings
    top = Pi.reshape(rings, n, 3)[-1]
    a_top = np.arctan2(top[:, 0] - centre[0], top[:, 2] - centre[2])
    o = np.argsort(a_top); a_top = a_top[o]; y_top = top[o, 1]
    ang = np.arctan2(V[:, 0] - centre[0], V[:, 2] - centre[2])
    covered = (ang >= a_top[0]) & (ang <= a_top[-1])          # the collar is open at the front
    yt = np.interp(ang, a_top, y_top)
    s = np.clip((yt + band - V[:, 1]) / (2 * band), 0, 1) * covered
    d, j = cKDTree(Pi).query(V)
    W2 = (1 - s[:, None]) * W + s[:, None] * Wi[j]
    V2 = V.copy()
    rel = V[:, [0, 2]] - centre[[0, 2]]
    r = np.linalg.norm(rel, axis=1)
    rc = np.linalg.norm(Pi[j][:, [0, 2]] - centre[[0, 2]], axis=1) - clearance
    pull = covered & (V[:, 1] < yt) & (r > rc)
    scale = np.where(pull, rc / np.maximum(r, 1e-9), 1.0)
    V2[:, 0] = centre[0] + rel[:, 0] * scale
    V2[:, 2] = centre[2] + rel[:, 1] * scale
    return V2, W2, int(pull.sum()), int((s > 0).sum())
