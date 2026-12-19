"""R02 open white shirt, dark folded lapels and their narrow edge binding."""

import numpy as np
from scipy.sparse.csgraph import connected_components

from finish_mesh import bell, deform, ease, unit
from meshutil import adjacency, vertex_normals, weld

from .condition import constrain


def neckline(v):
    u = v.copy()
    x, y, z = v.T
    w = ease((1490 - y) / 47)
    # The head has a straight cut at the base. Taper it down to a sternum
    # contained within the shirt. Retain the tendons where they meet the jaw.
    u[:, 0] += w * (-0.237 * (x + 7.0) - 1.4)
    u[:, 2] += w * (-0.224 * (z + 15.0) - 1.7)
    u[:, 2] -= 1.7 * bell(y, 1469, 24) * bell(abs(x + 6), 20, 8) * ease((-z - 36) / 17)
    return u


def panels(actor):
    part = actor.by_name("Skin")
    v = part["POSITION"].astype(float) * 1000
    w, t, inv = weld(v, part["indices"], tol=0.001)
    _, group = connected_components(adjacency(t, len(w)))
    out = np.zeros((len(v), 3))
    u = w.copy()
    from . import sewing

    sewing.neckband(actor.by_name("R02_casualsuit"))
    edges = []
    for k in np.where(np.bincount(group) == 100)[0]:
        idx = np.flatnonzero(group == k)
        x, y, z = w[idx].T
        sign = np.sign(x.mean())
        order = np.argsort(np.arctan2((x + 6) * sign, -z - 15))
        row = np.rint((y - y.min()) / 8.0).astype(int)
        f = np.empty(len(idx))
        for level in range(5):
            ids = order[row[order] == level]
            f[ids] = np.linspace(0.0, 1.0, len(ids))
        b = row / 4.0
        pos, dense = sewing.leaf(actor, part, sign, f, b)
        u[idx] = pos
        include = np.isin(inv, idx)
        sewing.bind(part, include, dense[np.searchsorted(idx, inv[include])])
        edges.append(idx[np.argsort(row + (f > 1e-4) * 10)[:5]])
        out[include, 0] = 2.0
        out[include, 1:] = np.c_[f, b][np.searchsorted(idx, inv[include])]
    stitch(part, inv, np.stack(edges))
    constrain(w, t, u)
    touched = out[:, 0] > 1.5
    part["POSITION"][touched] = u[inv[touched]] / 1000
    n = vertex_normals(u, t)
    part["NORMAL"][touched] = unit(0.78 * n[inv[touched]] + 0.22 * part["NORMAL"][touched])
    return out


def stitch(part, inv, centers):
    j, w = part["JOINTS_0"], part["WEIGHTS_0"]
    for pair in centers.T:
        ids = np.flatnonzero(np.isin(inv, pair))
        allowed = np.eye(23)[j[ids]]
        common = allowed.sum(1).all(0)
        blend = (w[ids, :, None] * allowed).sum(1).mean(0) * common
        if blend.sum() < 0.5:
            raise ValueError("diverging R02 collar seam")
        w[ids] = (blend / blend.sum())[j[ids]]


def poplin(f, b):
    # A turned-down white leaf above the softer stand and placket.
    fall = 0.13 + 0.094 * (1.0 - b)
    q = f - fall
    value = 129.0 - 30.0 * ease((f - 0.43) / 0.57) - 24.0 * (1.0 - b) ** 2
    value += 36.0 * ease((q + 0.042) / 0.073) + 14.0 * b + 5.2 * bell(f, 0.30, 0.105)
    value -= 26.0 * bell(q, -0.027, 0.033) + 16.0 * bell(f, 0.008, 0.026)
    value += 12.2 * bell(b, 0.94, 0.06) + 9.0 * bell(q, 0.025, 0.018)
    value += 1.4 * np.sin(165.0 * f + 0.15 * b) + 1.1 * np.sin(105.0 * b + 0.036 * f)
    return value[:, None] * np.array([1.0, 0.982, 0.972])


def lapel_chart(actor):
    p = actor.by_name("R02_casualsuit")
    v, t, b = weld(p["POSITION"], p["indices"])
    # Pairs of 14 x 72 sheets running from the seam up to the crease
    # and down to the bound edge. Read from the original face order so
    # that the coordinates stay continuous even at atlas seams.
    tri = t[-4028:]
    i = np.arange(1008).reshape(14, 72)[:-1, :-1].ravel()
    f = np.stack([np.c_[i, i + 1, i + 73], np.c_[i, i + 73, i + 72]], axis=1).reshape(-1, 3)
    q = np.vstack([f, 1008 + f[:, ::-1]])
    index = np.zeros(2016, int)
    index[q] = tri[: len(q)]
    if not np.array_equal(index[q], tri[: len(q)]):
        raise ValueError("R02 lapel layout changed")
    lut = np.full(len(v), -1)
    lut[index] = np.arange(2016)
    return lut[b]


def lower(p):
    x, y, z = (p * 1000).T
    # The outer fall has to clear the sling on the right shoulder. Let
    # the free tip settle towards the chest and keep both bindings aligned.
    avg = ease((-z - 78.0) / 32) * ease((1458.0 - y) / 41)
    lifted = ease((x - 8.0) / 40.0)
    depth = (9.4 - 9.4 * lifted) * avg
    depth += 3.5 * bell(x, -21.0, 10.0) * bell(y, 1388.0, 8.0) * bell(z, -106.3, 4.0)
    shift = avg * bell(x, -9.0, 27.0) * 2.7
    inward = 5.4 * bell(x, 70.0, 19.0) * bell(y, 1421.0, 14.0) * bell(z, -70.0, 24.0)
    return p + np.c_[shift - 0.3 * inward, -0.71 * shift - 0.58 * inward, depth + inward] / 1000


def lay_lapel(actor):
    coat = actor.by_name("R02_casualsuit")
    on = lapel_chart(actor) >= 0
    # Match the trim analytically to the fall without involving the sleeves.
    leaf = {k: v[on].copy() for k, v in coat.items() if k in ("POSITION", "NORMAL", "TANGENT")}
    leaf["material"] = coat["material"]

    def press(p):
        x, y, z = (p * 1000.0).T
        pull = 5.95 * bell(x, -72.8, 12.0) * bell(y, 1426.0, 18.0) * bell(z, -47.0, 27.0)
        return lower(p) + np.c_[-pull, -0.1 * pull, -0.31 * pull] / 1000.0

    deform(leaf, press)
    for k in ("POSITION", "NORMAL", "TANGENT"):
        coat[k][on] = leaf[k]
    deform(actor.by_name("R02_Piping"), lower)


def wool(coord, src, normal):
    folded = coord[:, 3] > 0.5
    x, y, z, _, i, j, back = coord[folded].T
    # Sewn binding: seam parallel to the entire outer rim, through UV
    # chart boundaries, with an independent inner stand and turn line.
    u = 6.58 * i
    v = 4.4 * j
    grain = np.sin(0.61 * u + 1.4 * v + np.cos(0.74 * v + 0.07 * z)) + 0.76 * np.sin(
        0.31 * u + 4.98 * v + 0.42 * z
    )
    grain += 0.71 * np.cos(2.18 * x + 1.15 * y - 2.21 * z + np.cos(u * 0.68))
    hem = bell(j, 12.02, 0.19)
    seam = hem * (0.57 + 0.5 * np.sin(1.75 * u))
    roll = bell(j, 6.32, 0.85)
    if normal:
        a = 4.5 * grain + 2.0 * np.sin(0.47 * u + 1.6 * v)
        b = 3.7 * np.sin(0.37 * u + 1.1 * v + 0.16 * x)
        b += 13.0 * bell(j, 12.02, 0.28) * np.sin((j - 12.0) * 8.9)
        src[folded] = np.c_[128.0 + a, 128.0 + b, 254.6 - 0.002 * (a * a + b * b)]
    else:
        inside = ease((6.2 - j) / 2.4)
        crest = 5.8 * roll + 1.55 * bell(j, 8.0, 1.0)
        fold = 1.21 * np.sin(0.042 * u + 0.037 * z) - 1.56 * np.sin(0.11 * u + 0.071 * v + 0.009 * y)
        shadow = (
            12.0 * inside + 4.1 * back + 5.0 * bell(j, 13.0, 0.45) + 0.071 * np.maximum(0.0, 1419.0 - y)
        )
        shift = crest + fold + 1.41 * grain - shadow + 8.5 * seam - 6.0 * bell(j, 11.77, 0.14)
        src[folded] = np.array([52.0, 61.0, 60.0]) + shift[:, None]
    return src


def tailor(actor):
    from .garment import bake

    jacket = actor.by_name("R02_casualsuit")
    code = lapel_chart(actor)
    fields = np.c_[code >= 0, code % 72, (code % 1008) // 72, code // 1008]
    for normal in (False, True):
        bake(actor, jacket, fields, wool, normal)
