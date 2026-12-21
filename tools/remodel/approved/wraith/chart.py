"""UV development for a skin with recessed orbital rims and an open mouth."""

import numpy as np
from meshutil import vertex_normals, weld
from pupils.shape import unit
from scipy.sparse import coo_matrix, diags
from scipy.sparse.linalg import spsolve


def planar(p, t, target, weight=0.0025):
    a, b, c = p[t].transpose(1, 0, 2)
    axis = unit(b - a)
    l = np.linalg.norm(b - a, axis=-1)
    h = np.linalg.norm(np.cross(c - a, axis), axis=1)
    y = np.sum(axis * (c - a), axis=-1) + 1j * h
    z = np.column_stack([y - l, -y, l]) / np.sqrt(l * h)[:, None]
    A = coo_matrix(
        (z.ravel(), (np.repeat(np.arange(len(t)), 3), t.ravel())), shape=(len(t), len(p))
    ).tocsr()
    w = np.broadcast_to(weight, len(p))
    goal = target[:, 0] + 1j * target[:, 1]
    r = spsolve(A.conj().T @ A + diags(w), w * goal)
    return np.c_[r.real, r.imag]


def orient(q, t):
    a, b, c = q[t].transpose(1, 0, 2)
    b, c = b - a, c - a
    return b[:, 0] * c[:, 1] - b[:, 1] * c[:, 0]


def divide(v, t, n):
    shell = t[(t < n).all(1)]
    x, y, z = v[shell].mean(1).T
    face = (z < -28.0) & (y > -99.0) & (y < 136.0)
    for side, mask in [(0, face), (1, ~face & (x > 0.0)), (-1, ~face & (x <= 0.0))]:
        ids, f = np.unique(shell[mask], return_inverse=True)
        p = v[ids]
        x, y, z = p.T
        target = np.c_[z * side if side else x, -y]
        yield side, ids, p, f.reshape(-1, 3), target


def fit(q, x0, x1, y0, y1):
    return (q - q.min(0)) / np.ptp(q, axis=0) * [x1 - x0, y1 - y0] + [x0, y0]


def head(v, t, n):
    for s, ids, p, f, target in divide(v, t, n):
        q = planar(p, f, target, 0.0035)
        if np.any(orient(q, f) <= 0):
            raise ValueError("head fold")
        rect = {
            0: (834.0, 190.0, 8.0, 725.0),
            1: (176.0, 8.0, 8.0, 511.0),
            -1: (1016.0, 848.0, 8.0, 511.0),
        }
        yield ids, f, fit(q, *rect[s])
    ids, faces = np.unique(t[(t >= n).any(1)], return_inverse=True)
    f = faces.reshape(-1, 3)
    p = v[ids]
    q = planar(p, f, p[:, :2] * [1.0, -1.0], 0.002)
    if np.any(orient(q, f) <= 0):
        raise ValueError("lip fold")
    yield ids, f, fit(q, 1016.0, 848.0, 529.0, 719.0)


def maps(v, t, n, panels):
    nv = vertex_normals(v, t)
    V = []
    T = []
    U = []
    N = []
    for ids, f, q in head(v, t, n):
        T.append(f + sum(map(len, V)))
        V.append(v[ids])
        U.append(q)
        N.append(nv[ids])
    skin = sum(map(len, V))
    for i, (w, f) in enumerate(panels):
        T.append(f + sum(map(len, V)))
        p = w.reshape(-1, 3)
        V.append(p)
        u, tri, b = weld(p, f, tol=0.0001)
        N.append(vertex_normals(u, tri)[b])
        if i >= 4:
            y = 568.0 + (i - 4) * 93.0
            U.append(
                np.stack(
                    np.meshgrid(
                        np.linspace(175.0, 8.0, w.shape[1]),
                        y + np.array([17.0, 11.0, 0.0, -11.0, -17.0]),
                    ),
                    axis=-1,
                ).reshape(-1, 2)
            )
            continue
        h = np.array(
            [
                1.0,
                0.982,
                0.964,
                0.926,
                0.85,
                0.755,
                0.607,
                0.45,
                0.29,
                0.157,
                0.075,
                0.036,
                0.018,
                0.0,
            ]
        )
        U.append(
            np.stack(
                np.meshgrid(np.linspace(1017.0, 7.0, w.shape[1]), 740.0 + 72.0 * i + 60.0 * h),
                axis=-1,
            ).reshape(-1, 2)
        )
    return np.vstack(V), np.vstack(T), np.vstack(U) / 1024.0, np.vstack(N), skin


def eyes(v, t):
    uv = np.empty((len(v), 2))
    for s in [-1.0, 1.0]:
        m = v[:, 0] * s > 0.0
        q = v[m]
        f = (np.cumsum(m) - 1)[t[m[t].all(1)]]
        u = planar(q, f, q[:, :2] * [1.0, -1.0], 0.12)
        if np.min(orient(u, f)) <= 0:
            raise ValueError("corneal fold")
        offset = 0.50 if s > 0 else 0.0
        uv[m] = fit(u, 0.797, 0.203, 0.02 + offset, 0.48 + offset)
    return uv


def install(p, v, t, uv=None, n=None):
    n = vertex_normals(v, t) if n is None else n
    p["POSITION"] = (v * 0.001).astype("f")
    p["indices"] = t.astype("uint16")
    p["NORMAL"] = unit(n).astype("f")
    if "TEXCOORD_0" in p:
        if uv is None:
            uv = np.full((len(v), 2), 0.5)
        p["TEXCOORD_0"] = uv.astype("f")
    if "TANGENT" in p:
        from entities.core import tangents

        p["TANGENT"] = tangents(v, p["NORMAL"].astype(float), uv, t).astype("f")
