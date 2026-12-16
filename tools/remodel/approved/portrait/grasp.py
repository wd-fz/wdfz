"""R01–03. Reshape the four fingertips and opposable thumb in palm space.

Positions here and in the uniform fitting steps use millimetres. Restore
the original UV seams, normals and tangent handedness on writeback.
"""

import numpy as np
from clearance import Rig
from finish_mesh import ease
from meshutil import adjacency, vertex_normals, weld
from portrait.condition import constrain
from portrait.sportswear import surface
from portrait.xu_action import bind
from scipy.sparse.csgraph import connected_components
from scipy.spatial.transform import Rotation


def narrow(v, t, w, k):
    x, y, z = v.T
    q = v.copy()
    base = ease((-y - 11) / 80)
    thumb = ease((-z - 29.0) / 28.0) * ease((y + 104.0) / 13.0) * ease((-y - 16.0) / 52.0)
    q[:, 0] -= base * (4.2 + 0.12 * (x - 9.0))
    q[:, 0] += 7.3 * thumb
    q[:, 1] -= 12.1 * thumb
    q[:, 2] += base * (-0.14 * z - 2.0) + 11.5 * thumb
    f = y < -116.0
    A = adjacency(t, len(v))
    n, g = connected_components(A[f][:, f])
    j = np.flatnonzero(f)
    digits = sorted(
        [j[g == l] for l in range(n) if (g == l).sum() > 10], key=lambda i: v[i, 2].mean()
    )
    if len(digits) != 4:
        raise ValueError("Hand branch count")
    for i, ix in enumerate(digits):
        tip = ease((-y[ix] - 116.0) / [48.0, 58.0, 52.0, 18.0][i])
        q[ix, 2] += [10.0, 1.0, -4.2, -10.0][i] * tip
        q[ix, 1] -= [4.0, 0.0, 3.0, 9.0][i] * tip
        q[ix, 0] += [-2.0, -0.4, 1.3, 2.1][i] * tip
    smooth = 0.08 * base + 0.18 * thumb
    for _ in range(3):
        q += smooth[:, None] * (A @ (q - v) / A.sum(1).A - q + v)
    amt = ease((-y - 69.0) / 52.0) * (1.0 - ease((-z - 42.0) / 17.0) * ease((y + 115.0) / 24.0))
    w[:, k] += w[:, k + 1] - amt
    w[:, k + 1] = amt
    constrain(v, t, q, verbose=False, min_cos=0.35, min_area=0.36)
    return q


def open_thumb(v, t, side):
    off = 30.7 if side == "R" else 19.9
    r = Rotation.from_euler("y", off, degrees=True).as_matrix()
    ids = np.flatnonzero(v[:, 1] < -58.0)
    A = adjacency(t, len(v))
    m, l = connected_components(A[ids][:, ids])
    thumb = ids[l == np.argsort(-np.bincount(l))[1]]
    extent = np.zeros(len(v))
    extent[thumb] = ease((-v[thumb, 1] - 58.0) / 39.0)
    for _ in range(7):
        extent = 0.63 * extent + 0.37 * (A @ extent / A.sum(1).A1)
    q = v + extent[:, None] * np.array([9.0, 10.0, -11.0]) @ r.T
    constrain(v, t, q, min_cos=0.35, min_area=0.32, verbose=False)
    return q


def grip(v, t, q, offset, w, k, sport):
    """Taper the right finger group around the torch, holding the thumb apart.

    The torch pivots about the middle knuckle. The two underlying meshes
    have different thumb roots and the sports kit has a rotated digit axis.
    """
    ix = np.flatnonzero(v[:, 1] < (-58 if sport else -68))
    _, g = connected_components(adjacency(t, len(v))[ix][:, ix])
    use = np.ones(len(v), dtype=bool)
    use[ix[g == np.argsort(-np.bincount(g))[1]]] = False
    axis = Rotation.from_euler("y", 30.7 if sport else 0.0, degrees=True).as_matrix()
    center = offset @ axis
    _, y, z = (q @ axis - center).T
    radius = (abs(center[1]) - y) * (1.125 if sport else 1.0)
    radius += np.maximum(z - 8.0, 0.0) * ease((-y - 1.0) / 26.0) * 0.62
    start = 69.0 if sport else 75.0
    flex = ease((radius - start) / (142.0 - start))
    w[use, k] += w[use, k + 1] - flex[use]
    w[use, k + 1] = flex[use]


def palms(actor, role, *, curl=narrow):
    p = actor.by_name("Skin")
    rig = Rig(actor.g)
    B = np.linalg.inv(rig.ibm)
    names = [actor.doc["nodes"][n]["name"] for n in rig.joints]
    v, t, b = weld(p["POSITION"].astype(float) * 1.0e3, p["indices"], 0.001)
    _, label = connected_components(adjacency(t, len(v)))
    w = np.zeros((len(v), len(B)))
    w[b] = (np.eye(len(B))[p["JOINTS_0"]] * p["WEIGHTS_0"][:, :, None]).sum(1)
    for side, sgn in [("R", 1), ("L", -1)]:
        k = names.index("Hand" + side)
        take = label == np.bincount(label[w[:, k] > 0.75]).argmax()
        if take.sum() != (2049 if role == "qiao" else 1689):
            raise ValueError("palm")
        s = np.array([sgn, 1, 1])
        origin = B[k, :3, 3] * 1.0e3
        up = (v[take] - origin) * s
        faces = (np.cumsum(take) - 1)[t[take[t].all(1)]]
        idx = take[b]
        back = (np.cumsum(take) - 1)[b[idx]]
        ww = w[take].copy()
        q = open_thumb(up, faces, side) if role == "qiao" else curl(up, faces, ww, k)
        if side == "R":
            grip(up, faces, q, (B[k + 1, :3, 3] - B[k, :3, 3]) * 1000.0, ww, k, role == "qiao")
        if role != "qiao" or side == "R":
            ww = np.maximum(ww, 0.0)
            ww /= ww.sum(1, keepdims=True)
            bind(p, idx, back, ww)
        target = q * s + origin
        blend = ease(np.linalg.norm(q - up, axis=1) / 1.0)
        p["POSITION"][idx] = target[back] * 0.001
        surface(p, idx, vertex_normals(target, faces)[back], blend[back])
