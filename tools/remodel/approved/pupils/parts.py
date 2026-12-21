"""Address signed mesh islands without merging UV charts or changing GLB indices."""

import numpy as np
from meshutil import adjacency, vertex_normals
from portrait.sportswear import partslist, surface
from scipy.sparse.csgraph import connected_components


def piece(a, mat, n=None):
    p, _, _, v, F, b, g = partslist(a, mat)
    m = np.ones(len(v), bool) if n is None else np.isin(np.bincount(g)[g], np.atleast_1d(n))
    if not m.any():
        raise ValueError((mat, n))
    r = m[b]
    idx = np.cumsum(m) - 1
    return p, v[m], idx[F[m[F].all(1)]], r, idx[b[r]]


def head(a):
    return piece(a, "Skin", {"class_boy": 6857, "class_girl": 6616}.get(a.role, 6857))


def unfold(a):
    # Four split normal pairs on either side of the UV seam collapsed into
    # one location above the left ear. Separate them before geometric welding.
    # The GLB retains the same loops, triangle indices, UVs and split normals.
    p = a.by_name("Skin")
    pair = np.array([[14022, 15891], [14021, 15892], [14026, 16257], [14028, 16254]])
    pos = p["POSITION"]
    if np.any(pos[pair] != pos[pair[0, 0]]) or np.any(
        p["NORMAL"][pair[:, 0]] != p["NORMAL"][pair[:, 1]]
    ):
        raise ValueError("fringe")
    line = pos[[15872, 15890, 15868, 16252, 16253]]
    mid = 0.5 * (line[:-1] + line[1:])
    pos[pair] += (0.79 * (mid - mid.mean(0)))[:, None]


def teeth(actor, sx=0.96):
    p, v, t, r, b = piece(actor, "teeth_base")
    n, g = connected_components(adjacency(t, len(v)))
    if n != 14:
        raise ValueError("dental layout")
    d = np.array([v[g == i].mean(0) for i in range(n)])
    u = v.copy()
    for k in range(n):
        m = g == k
        q = v[m] - d[k]
        # Retain the tilted incisal edge above the lower lip.
        upper = k in [1, 3, 5, 7, 10, 12]
        bias = 0.044 if upper else 0.23
        q[:, 0] -= bias * q[:, 1]
        q[:, 0] *= sx * (0.94 if k in [0, 1, 2, 4, 12, 13] else 1.0)
        q[:, 0] += bias * 0.86 * q[:, 1]
        q[:, 2] *= 0.91
        q[:, 1] *= 0.88 if k != 13 else 0.73
        shift = np.array([-0.42, 0.0, -0.15])
        shift[0] += 0.016 * (d[k, 0] + 4.0)
        if k == 13:
            shift[1] += 1.44
            shift[0] -= 0.22
        shift[1] += 0.44 if not upper else -0.5
        u[m] = q + d[k] + shift
    p["POSITION"][r] = u[b] * 0.001
    surface(p, r, vertex_normals(u, t)[b], np.ones(len(b)))


def restore_tip(actor):
    """Recover the two collapsed six-point rings under the boy's right sideburn."""
    from finish_mesh import unit

    part = actor.by_name("Skin")
    rings = np.array(
        [[13955, 13956, 13982, 13983, 13995, 13957], [14008, 14009, 14010, 14011, 14013, 14012]]
    )
    xyz = part["POSITION"][rings].astype(float) * 1000.0
    mid = xyz.mean(axis=1)
    if np.max(np.linalg.norm(xyz - mid[:, None], axis=2)) > 0.001:
        raise ValueError("unexpected sideburn layout")
    mid[0] += [-3.55, 0.21, -0.16]
    mid[1] += [0.14, -0.44, -0.26]
    axis = unit(mid[1] - mid[0])
    up = part["NORMAL"][rings[0, 0]].astype(float)
    cross = unit(np.cross(up, axis))
    up = unit(np.cross(axis, cross))
    phi = np.arange(6)[:, None] * (np.pi / 3.0)
    radial = np.cos(phi) * up + np.sin(phi) * cross
    radii = np.array([0.54, 0.22])[:, None, None]
    part["POSITION"][rings] = (mid[:, None] + radial * radii) * 0.001
    part["NORMAL"][rings] = unit(radial + 0.08 * axis)


def fingertips(actor):
    """Round the paired creases at the tip of each thumb after closing the hand."""
    from finish_mesh import unit

    p, v, t, r, b = piece(actor, "Skin", 1689)
    a, x, c = v[t].transpose(1, 0, 2)
    normal = unit(np.cross(x - a, c - a))
    nearby = unit(vertex_normals(v, t)[t].mean(1))
    tight = t[(normal * nearby).sum(1) < 0.22]
    if not len(tight):
        return
    neighbors = adjacency(t, len(v))
    degree = neighbors.sum(1).A
    amount = np.zeros((len(v), 1))
    amount[tight] = 1.0
    strength = amount + 0.45 * (neighbors @ amount / degree) * (1.0 - amount)
    q = v + 0.18 * strength * (neighbors @ v / degree - v)
    p["POSITION"][r] = q[b] * 0.001
    surface(p, r, vertex_normals(q, t)[b], np.minimum(1.0, strength[b, 0] * 5.0))
