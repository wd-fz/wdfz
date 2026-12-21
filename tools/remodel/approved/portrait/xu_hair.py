"""R04. Lash anchors, eye shells and face-framing panels."""

import numpy as np
from finish_mesh import ease, unit
from meshutil import adjacency, vertex_normals, weld
from portrait.condition import constrain
from portrait.hair import closest
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter, gaussian_filter1d
from scipy.sparse.csgraph import connected_components

from .xu_mesh import panels


def attach(actor, v, t):
    part = actor.by_name("R04_Locks")
    base = 6384
    pts = part["POSITION"][base:].astype(float) * 1e3
    faces = part["indices"]
    tri = faces[faces.min(axis=1) >= base].astype(int) - base
    src = pts.reshape(86, 4, 4, 3)
    q = src.copy()
    origin = src[:, 0].mean(1)
    near, norm = closest(v, t, origin)
    ((origin - near) * norm).sum(1)
    # Place each ring inside the outer eyelid. Anchor the whole strand without shearing any segment.
    for k in range(16):
        first = q[:, 0].reshape(-1, 3)
        nearest, normal = closest(v, t, first)
        inside = ((first - nearest) * normal).sum(1).reshape(-1, 4)
        edge = inside.max(1)
        shift = np.maximum(0.0, edge + 0.138)
        if shift.max() < 0.001:
            break
        offset = -(shift[:, None] * normal.reshape(-1, 4, 3)[np.arange(86), np.argmax(inside, axis=1)])
        q += offset[:, None, None, :]
    print("lash root depth", edge.min().round(3), edge.max().round(3), len(edge[edge > 0.0]))
    # Natural taper. Restore a fine curve by bringing the tips away from a straight cone.
    direction = q[:, -1].mean(1) - q[:, 0].mean(1)
    scale = np.sign(direction[:, 1])
    q[:, 1, :, 1] -= 0.057 * scale[:, None]
    q[:, 2, :, 1] -= 0.08 * scale[:, None]
    q[:, 3, :, 1] += 0.19 * scale[:, None]
    q[:, 1:, :, 2] += (np.abs(direction[:, None, None, 2]) * 0.027) * np.arange(1.0, 4.0)[
        None, :, None
    ]
    target = q.reshape(-1, 3)
    constrain(pts, tri, target, min_area=0.061, min_cos=0.076)
    part["POSITION"][base:] = target * 0.001
    part["NORMAL"][base:] = vertex_normals(target, tri)


def layers(a):
    p = a.by_name("high-poly")
    v, t, b = weld(p["POSITION"].astype(float) * 1000.0, p["indices"], 0.001)
    n, g = connected_components(adjacency(t, len(v)))
    for k in range(n):
        name = "eye" + str(k)
        sel = g == k
        idx = sel[b]
        f = t[sel[t].all(1)]
        inv = np.cumsum(sel) - 1
        yield name, p, idx, inv[b[idx]], v[sel], inv[f]


def eyes(actor, res):
    for name, p, idx, b, v, t in layers(actor):
        q = res[name]
        p["POSITION"][idx] = q[b] / 1000.0
        src = p["NORMAL"][idx]
        n = unit(0.86 * src + 0.14 * vertex_normals(q, t)[b])
        p["NORMAL"][idx] = n
        if "TANGENT" in p:
            tan = p["TANGENT"][idx, :3]
            p["TANGENT"][idx, :3] = unit(tan - n * (tan * n).sum(1, keepdims=True))


def temple(P, t, h, ht):
    side = np.sign(P[17, :, 0].mean())
    left = [
        [0, 24, 1659, -89, 4.2, 3.9],
        [4, 34, 1643, -99, 6.8, 5.4],
        [8, 41, 1629, -101, 6.5, 5.7],
        [12, 48, 1614, -99, 5.5, 4.7],
        [15, 54.5, 1602, -93, 4.2, 4.9],
        [18, 59, 1591, -84, 2.8, 3.9],
        [20, 61, 1584, -77, 2.6, 3.5],
        [23, 65, 1573, -65, 2.2, 2.7],
        [26, 67, 1561, -52, 1.87, 2.13],
        [30, 69.7, 1544, -42, 0.9, 1.14],
        [33, 71, 1531, -35, 0.34, 0.59],
        [35, 67, 1523, -30, 0.071, 0.12],
    ]
    right = [
        [0, 8, 1659, -91, 6.9, 4.2],
        [4, 16, 1644, -102, 9.3, 5.6],
        [8, 26, 1629, -107, 11.9, 6.1],
        [12, 32, 1614, -109, 12.1, 6.4],
        [16, 39, 1599, -110, 11.8, 6.7],
        [19, 44, 1588, -107, 11.2, 6.2],
        [21, 49, 1580, -102, 10.9, 5.3],
        [23, 54, 1573, -94, 10.2, 4.9],
        [26, 61, 1564, -78, 8.2, 3.4],
        [29, 68, 1553, -58, 6.1, 3.3],
        [32, 69, 1542, -41, 3.8, 2.4],
        [34, 69, 1536, -33, 1.7, 1.3],
        [35, 68, 1532, -27, 0.095, 0.125],
    ]
    S = np.array(left if side < 0 else right)
    x, y, z, r, d = PchipInterpolator(S[:, 0], S[:, 1:])(np.arange(len(P))).T[:, :, None]
    th = np.arange(17)[None] * np.pi / 8.0
    U = -np.sin(th) * r
    V = np.cos(th) * d
    q = np.stack((x * side + U, y + 0.093 * U * side - 0.04 * V, z + V + 0.17 * side * U), -1)
    for i in range(5):
        base, n = closest(h, ht, q[:, :16].reshape(-1, 3))
        signed = ((q[:, :16].reshape(-1, 3) - base) * n).sum(1).reshape(-1, 16)
        idx = signed.argmin(1)
        offset = np.maximum(0.0, 0.89 - signed.min(1))
        if offset.max() < 0.003:
            break
        k = offset[:, None] * n.reshape(-1, 16, 3)[np.arange(36), idx]
        q += (0.82 * k + 0.52 * gaussian_filter1d(k, 1.55, axis=0))[:, None]
    ix = np.arange(q.size // 3)
    ix[16::17] -= 16
    f = ix[t]
    v = P.reshape(-1, 3)
    q = q.reshape(-1, 3)
    constrain(v, f, q, min_cos=0.045, min_area=0.048)
    q = q[ix]
    normal = vertex_normals(q, f)[ix]
    blend = np.repeat(0.3 + 0.52 * ease((np.arange(len(P)) - 12.0) / 19.0), 17)[:, None]
    n = unit(normal * blend + (1.0 - blend) * unit(q - [0, 1575, -5]))
    return q, n


def put(p, r, t, q, n):
    p["POSITION"][r] = q[t] * 0.001
    p["NORMAL"][r] = n[t]
    if "TANGENT" in p:
        tan = p["TANGENT"][r, :3]
        p["TANGENT"][r, :3] = unit(tan - n[t] * np.sum(tan * n[t], -1, keepdims=True))


def shell(p, raw, t, q):
    pts = q.reshape(-1, 3)
    remap = np.arange(len(pts))
    remap[108 : 109 * 18 : 109] -= 108
    normal = vertex_normals(pts, remap[t])[remap].reshape(q.shape)
    rounded = unit(gaussian_filter(normal, (0.78, 1.02, 0), mode="nearest"))
    rounded[:18, 0] = rounded[:18, -1] = unit(rounded[:18, 0] + rounded[:18, -1])
    n = rounded.reshape(-1, 3)[t]
    p["POSITION"][raw] = pts[t] * 0.001
    p["NORMAL"][raw] = n
    if "TANGENT" in p:
        tan = p["TANGENT"][raw, :3]
        p["TANGENT"][raw, :3] = unit(tan - n * (tan * n).sum(-1, keepdims=True))


def fit(a, h, ht):
    items = list(panels(a))
    n, p, r, t, i, P = items[0]
    from .xu_bob import design, settle

    q = design(P)
    settle(P.reshape(-1, 3), t, q.reshape(-1, 3), h, ht)
    shell(p, r, t, q)
    from .xu_gloss import root_uv
    from .xu_strands import flow

    for name, m, raw, f, j, U in items[1:]:
        y, N = temple(U, f, h, ht)
        put(m, raw, f, y, N)
    flow(a, q)
    root_uv(p, r, t)
    a.hair_panels = items
