"""R01 shirt leaves and outer jacket. Keep split UVs, thickness and joint slots."""

import numpy as np
from scipy.sparse.csgraph import connected_components

from finish_mesh import bell, ease, unit
from meshutil import adjacency, vertex_normals, weld


def shape_polo(actor):
    p = actor.by_name("Skin")
    v = p["POSITION"].astype(float) * 1000
    u, t, inv = weld(v, p["indices"], tol=0.001)
    _, labels = connected_components(adjacency(t, len(u)))
    right = np.zeros((len(v), 3))
    for group in np.where(np.bincount(labels) == 100)[0]:
        idx = np.where(labels == group)[0]
        if u[idx, 1].min() < 1400.0:
            continue
        x, y, z = u[idx].T
        side = np.sign(x.mean())
        # Front opening to side return, bottom to top.
        angle = np.arctan2(side * (x - 4.6), -z - 13.4)
        f = np.clip((angle - 0.1) / 1.35, 0, 1)
        b = np.clip((y - y.min()) / np.ptp(y), 0, 1)
        # Refold the formerly flat upper edge below the Adam's apple.
        # Approximate the trunk with elliptical sections coaxial with the
        # neck. The central placket sits on the jacket front, the returns
        # approach the nape under the blue stand collar.
        phi = 0.084 + 1.30 * f + 0.28 * ease((f - 0.62) / 0.38)
        rise = 1409.0 + 62.8 * f + 4.0 * np.sin(np.pi * f) - 8.5 * ease((f - 0.82) / 0.18)
        drop = 1396.0 + 55.0 * f - 9.0 * ease((f - 0.77) / 0.23)
        y0 = drop + (rise - drop) * b
        fold = 2.2 * np.sin(np.pi * b) - 1.8 * (1.0 - b) ** 3
        ax = 51.9 + (1467.0 - y0) * 0.174 + fold - 1.5 * side - 5.2 * ease((f - 0.68) / 0.32)
        az = 61.7 + (1467.0 - y0) * 0.237 + fold
        # The animator can bend the neck forward. Keep the high return on
        # the inside of the blue stand but out of the side of the neck.
        if side > 0:
            ax += 10.9 * ease((f - 0.65) / 0.35)
        else:
            ax += 1.37 * bell(f, 0.28, 0.19)
        u[idx, 0] = -6.0 + side * ax * np.sin(phi)
        u[idx, 1] = y0
        u[idx, 2] = (
            -11.4 - az * np.cos(phi) + side * 2.0 * f - 6.7 * (1.0 - side) * 0.5 * bell(f, 0.56, 0.34)
        )
        sel = labels[inv] == group
        right[sel, 0] = 1.0
        right[sel, 1:] = np.c_[f, b][np.searchsorted(idx, inv[sel])]
    take = right[:, 0] > 0
    p["POSITION"][take] = u[inv[take]] / 1000.0
    normals = vertex_normals(u, t)
    p["NORMAL"][take] = unit(0.39 * p["NORMAL"][take] + 0.61 * normals[inv[take]])
    return right


def cotton(c):
    f, b = c.T
    base = 134.0 + 45.0 * b - 12.0 * f - 53.0 * ease((f - 0.71) / 0.26) - 29 * bell(b, 0.02, 0.18)
    base += 12.0 * bell(b, 0.91, 0.075) - 9.0 * bell(b, 0.98, 0.026) + 6.0 * bell(f, 0.18, 0.12)
    base += 1.4 * np.sin(f * 219.0) + 1.5 * np.sin(b * 142.0)
    return base[:, None] * np.array([1.0, 0.981, 1.028])


def attach_polo(actor):
    from scipy.spatial import cKDTree

    skin = actor.by_name("Skin")
    body = actor.by_name("R01_casualsuit")

    def ids(p):
        v, f, b = weld(p["POSITION"], p["indices"])
        _, label = connected_components(adjacency(f, len(v)))
        sizes = np.bincount(label)
        return sizes[label[b]]

    collar = (ids(skin) == 100) & (skin["POSITION"][:, 1] > 1.38)
    count = len(actor.doc["skins"][0]["joints"])
    xyz = skin["POSITION"][collar]
    J = skin["JOINTS_0"][collar].astype(int)

    def rig(source):
        v = source["POSITION"]
        torso = (ids(source) > 1000) & (v[:, 1] > 1.32) & (v[:, 1] < 1.51) & (v[:, 2] < 0.04)
        joint = source["JOINTS_0"][torso].astype(int)
        weights = source["WEIGHTS_0"][torso]
        distance, k = cKDTree(v[torso]).query(xyz, k=9)
        w = np.exp(-((distance**2 - distance[:, :1] ** 2) / (0.012**2)))
        w /= w.sum(1, keepdims=True)
        dense = (np.eye(count)[joint] * weights[:, :, None]).sum(1)
        return np.einsum("ij,ijk->ik", w, dense[k])

    mix = ease((xyz[:, 1] - 1.418) / 0.040)
    combined = (1.0 - mix[:, None]) * rig(body) + mix[:, None] * rig(skin)
    out = np.take_along_axis(combined, J, axis=1)
    out /= out.sum(1, keepdims=True)
    skin["WEIGHTS_0"][collar] = out


def collar(actor):
    p = actor.by_name("R01_casualsuit")
    v = p["POSITION"].astype(float) * 1000
    u, f, inv = weld(v, p["indices"], tol=0.001)
    _, lab = connected_components(adjacency(f, len(u)))
    (g,) = np.where(np.bincount(lab) == 1008)[0]
    t = f[lab[f[:, 0]] == g]
    # Preserve the two seven-row leaves, including thickness on the rim.
    a = np.arange(504).reshape(7, 72)[:-1, :-1].ravel()
    F = np.stack((np.c_[a, a + 1, a + 73], np.c_[a, a + 73, a + 72]), axis=1).reshape(-1, 3)
    table = np.r_[F, F[:, ::-1] + 504]
    chart = np.empty(1008, int)
    chart[table] = t[: len(table)]
    assert np.array_equal(chart[table], t[: len(table)])
    at = chart.reshape(2, 7, 72)
    return p, u, f, inv, at


def raise_collar(actor):
    p, u, f, inv, at = collar(actor)
    src = u[at]
    x, y, z = src.transpose(3, 0, 1, 2)
    s = np.linspace(0.0, 1.0, 7)[None, :, None]
    front = ease((40.0 - z) / 60.0)
    end = ease((np.abs(np.linspace(-1.0, 1.0, 72)) - 0.73) / 0.27)[None, None, :]
    rise = (12.3 + front * (12.0 + 12.9 * ease((x - 10.0) / 44.0))) * s
    rise -= end * (8.0 * np.sin(np.pi * s) + 4.8 * (1.0 - s))
    u[at, 1] += rise
    u[at, 0] -= 2.2 * s * front
    u[at, 0] += np.sign(x) * end * np.sin(s * np.pi) * 3.9
    u[at, 2] -= front * 3.2 * s
    u[at, 2] += end * (1.0 - s) * 7.4
    keep = np.isin(inv, at.ravel())
    p["POSITION"][keep] = u[inv[keep]] / 1000
    normal = unit(0.28 * p["NORMAL"][keep] + 0.72 * vertex_normals(u, f)[inv[keep]])
    p["NORMAL"][keep] = normal
    t = p["TANGENT"][keep, :3]
    p["TANGENT"][keep, :3] = unit(t - np.sum(t * normal, axis=1, keepdims=True) * normal)
    x, y, z = p["POSITION"].T * 1000
    throat = (
        ease((y - 1403.0) / 18.0)
        * ease((40.0 - abs(x + 4.0)) / 18.0)
        * ease((-z - 49.0) / 18.0)
        * (~keep)
    )
    selected = throat > 0.001
    norm = p["NORMAL"][selected]
    guide = unit(
        np.c_[(x[selected] + 13.0) / 56.0, np.full(selected.sum(), 0.31), -np.ones(selected.sum())]
    )
    n = unit(norm + throat[selected, None] * (guide - norm))
    p["NORMAL"][selected] = n
    t = p["TANGENT"][selected, :3]
    p["TANGENT"][selected, :3] = unit(t - n * np.sum(n * t, axis=1, keepdims=True))
