"""A continuous collar using all five rows of the existing 64-point rib.

The two surrounding boundaries have 40 (shirt) and 82 (neck) points.
The inner 64 stations lie on the 82-point neck loop, with intermediate
neck points constrained to each segment. Do the reverse for the outside
edge, then share the two bone weights along the seams. Thus both rings
remain closed even under a linear combination of the skin transforms.
"""

import numpy as np
from scipy.optimize import linear_sum_assignment

from finish_mesh import bell, ease, unit
from meshutil import adjacency, vertex_normals

from .sportswear import partslist, prune, rig, surface


def boundaries(t):
    edges = np.sort(np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), axis=1)
    e, count = np.unique(edges, axis=0, return_counts=True)
    return np.unique(e[count == 1])


def layers(a):
    for mat, kind, count in [
        ("Skin", "neck", 8010),
        ("Skin", "band", 320),
        ("R03_casualsuit", "shirt", 5148),
    ]:
        p, v, t, u, f, b, l = partslist(a, mat)
        mask = np.bincount(l)[l] == count
        s = mask[b]
        verts = u[mask]
        back = (np.cumsum(mask) - 1)[b[s]]
        tri = (np.cumsum(mask) - 1)[f[mask[f].all(1)]]
        W = np.zeros((len(verts), 23))
        W[back[:, None], p["JOINTS_0"][s]] = p["WEIGHTS_0"][s]
        if not len(W) or W.sum(1).min() < 0.998:
            raise ValueError("Unexpected R03 neck rings")
        edges = boundaries(tri)
        edges = edges[verts[edges, 1] > 1370]
        yield kind, p, s, back, verts, tri, W, edges


def stations(v):
    phi = np.arctan2(v[:, 0] - 1.48, v[:, 2] + 3.50)
    col = np.rint(phi * (32 / np.pi)).astype(int) % 64
    if not np.all(np.bincount(col) == 5):
        raise ValueError("R03 collar rows")
    ids = np.lexsort((v[:, 1], col)).reshape(64, 5)
    return ids


CEN = np.array([1.48, 0.0, -3.5])


def phi(v):
    return np.arctan2(v[:, 0] - CEN[0], v[:, 2] - CEN[2])


def rail(v, e, t):
    ix = e[np.argsort(phi(v[e]))]
    if not np.all(adjacency(t, len(v))[ix, np.roll(ix, -1)].A):
        raise ValueError("non circular rim")
    return ix


def between(v, P, curve):
    return np.interp(phi(v), phi(P), curve, period=2 * np.pi)


def edgefit(a, b):
    # Choose ordered fine edge points for every coarse point.
    d = np.abs(np.exp(1j * phi(a))[:, None] - np.exp(1j * phi(b)))
    i, j = linear_sum_assignment(d * d)
    if (np.diff(np.r_[j, j[0]]) % len(b)).sum() != len(b):
        raise ValueError("wrong order")
    return j


def linked(a, b):
    j = edgefit(a, b)
    v = b.copy()
    for i, (l, r) in enumerate(zip(j, np.roll(j, -1))):
        k = np.arange(l, l + (r - l) % len(b) + 1) % len(b)
        d = np.linalg.norm(np.diff(b[k], axis=0), axis=1).cumsum()
        v[k[0]] = a[i]
        if len(k) > 2:
            v[k[1:-1]] = a[i] + (a[(i + 1) % len(a)] - a[i]) * (d[:-1] / d[-1])[:, None]
    return v


def seam(a, rise=12.0, tuck=3.45, crown=1.4):
    mem = {k: d for k, *d in layers(a)}
    _, _, _, strip, _, _, _ = mem["band"]
    ids = stations(strip)
    R = strip[ids]
    radial = R[:, 0] - CEN
    radial[:, 1] = 0
    norm = unit(radial)
    top = R[:, -1]
    foot = R[:, 0]
    rad = np.linalg.norm(radial, axis=1)

    def bandweight(x):
        w = np.zeros((len(x), 23))
        w[:, 2] = 0.66
        w[:, 3] = 0.34
        return w

    def setpart(name, q, act):
        p, s, b, v, t, w, e = mem[name]
        act[e] = 1.0
        w = w + (bandweight(q) - w) * act[:, None]
        mask = act[b] > 0.0
        m = s.copy()
        m[s] = mask
        back = b[mask]
        rig(p, m, prune(w[back]))
        if name == "shirt":
            return
        p["POSITION"][m] = q[back] * 0.001
        vn = vertex_normals(q, t)
        if name == "neck":
            A = adjacency(t, len(q))
            degree = A.sum(1).A
            for _ in range(3):
                vn = unit(vn + 0.45 * act[:, None] * (A @ vn / degree - vn))
        surface(p, m, vn[back], act[back])

    _, _, _, v, t, w, e = mem["shirt"]
    outer = linked(v[rail(v, e, t)], foot)
    d = v - CEN
    d[:, 1] = 0.0
    active = ease((between(v, foot, rad) + 39.0 - np.linalg.norm(d, axis=1)) / 31.0) * ease(
        (v[:, 1] - 1330.0) / 54.0
    )
    setpart("shirt", v, active)
    _, _, _, v, t, w, e = mem["neck"]
    E = rail(v, e, t)
    q = v.copy()
    d = v - CEN
    d[:, 1] = 0.0
    shape = ease((between(v, foot, foot[:, 1]) + 31.0 - v[:, 1]) / 34.0)
    # compress the invisible extension below the neck
    q[:, 1] += rise * shape
    q -= tuck * unit(d) * shape[:, None]
    selected = edgefit(top, v[E])
    inner = q[E[selected]]
    q[E] = linked(inner, q[E])
    # The hidden extension used to be a vertical cylinder set into the
    # clavicle. Continue the side planes towards the seam instead.
    h = np.maximum(0.0, q[:, 1] - between(q, inner, inner[:, 1]))
    direction = unit(d)
    dr = between(q, inner, np.linalg.norm((inner - CEN)[:, [0, 2]], axis=1))
    steep = 0.61 - 0.34 * ease((direction[:, 2] - 0.08) / 0.92) + 0.26 * direction[:, 0] ** 2
    aim = dr - h * steep / (1.0 + 0.015 * h)
    offset = (aim - np.linalg.norm((q - CEN)[:, [0, 2]], axis=1)) * ease((29.0 - h) / 19.0)
    offset[E] = 0.0
    q += direction * offset[:, None]
    from .condition import constrain

    constrain(v, t, q, verbose=False, min_area=0.075, min_cos=0.04)
    if np.max(np.abs(q[E[selected]] - inner)) > 1.0e-6:
        raise ValueError("neck seam moved")
    # Derive the falloff from the immutable bind stream. The portrait
    # sculpt adjusts these vertices slightly, even below the chin.
    _, region, index, *_ = mem["neck"]
    src = next(p for p in a.g.primitives() if p["material"] == "Skin")
    rest = np.empty_like(v)
    rest[index] = src["POSITION"][region].astype(float) * 1000.0
    act = ease((between(rest, foot, foot[:, 1]) + 34.0 - rest[:, 1]) / 28.0)
    setpart("neck", q, act)
    _, _, _, v, t, w, e = mem["band"]
    h = np.linspace(0.0, 1.0, 5)[None, :, None]
    q = v.copy()
    crest = norm.copy()
    crest[:, 1] = 1.0
    V = (
        outer[:, None]
        + h * (inner[:, None] - outer[:, None])
        + unit(crest)[:, None] * (np.sin(h * np.pi) * crown)
    )
    q[ids] = V
    setpart("band", q, np.ones(len(q)))


def tags(actor):
    from scipy.sparse.csgraph import connected_components

    p = actor.by_name("Skin")
    v = p["POSITION"] * 1000.0
    t = p["indices"]
    # Identify the rib before welding the coincident seam to the neck.
    _, l = connected_components(adjacency(t, len(v)))
    keep = np.bincount(l)[l] == 320
    if keep.sum() != 320:
        raise ValueError("R03 missing rib")
    # The old UV order is split across blocks of vertices. Use graph
    # distance from the shirt edge, not texture coordinates.
    from scipy.sparse.csgraph import dijkstra

    f = (np.cumsum(keep) - 1)[t[keep[t].all(1)]]
    edge = boundaries(f)
    A = adjacency(f, 320)
    _, c = connected_components(A[edge][:, edge])
    if len(edge) != 128 or c.max() != 1:
        raise ValueError("R03 rib boundary")
    r = np.linalg.norm((v[keep] - CEN)[edge][:, [0, 2]], axis=1)
    outer = edge[c == (1 if r[c == 1].mean() > r[c == 0].mean() else 0)]
    h = dijkstra(A, indices=outer, unweighted=True, min_only=True)
    if not np.array_equal(np.bincount(h.astype(int)), [64] * 5):
        raise ValueError("R03 rib depth")
    out = np.zeros_like(v)
    out[keep, 0] = 1.0
    out[keep, 1] = h * 0.25
    upper = v[keep][h == 4]
    out[:, 2] = v[:, 1] - between(v, upper, upper[:, 1])
    return out


def colour(P, out):
    height = P[:, 7]
    x, y, z = P[:, :3].T
    # Share the pigment over the front and rear of the neck. The old
    # side view contained a dark triangular patch behind the tendon.
    level = ease((96.0 - height) / 52.0) * ease((1531.0 - y) / 35.0)
    level = np.maximum(level, ease((48.0 - height) / 30.0))
    mix = level * ease((z + 96.0) / 20.0)
    fleck = 1.38 * np.cos(y * 1.12 - z * 2.66 + x * 3.33) + 1.41 * np.sin(y * 2.3 + x * 0.41 + z * 2.8)
    front = ease((-z - 9.0) / 34.0)
    central = bell(x, 0.0, 24.0)
    neck = bell(abs(x), 43.0, 10.0)
    tendon = z - 0.360 * (height - 54.0) + 21.0
    value = fleck - 16.0 * ease((6.0 - height) / 6.0)
    value -= 8.6 * ease((z + 21.0) / 50.0) + 7.1 * ease((height - 13.0) / 47.0)
    value -= 10.0 * ease((height - 52.0) / 34.0) * central * front
    value += neck * (3.04 * bell(tendon, 0.0, 11.0) - 2.35 * bell(tendon, 12.0, 8.0))
    value += front * (
        3.8 * bell(height, 11.0, 3.7) * bell(abs(x), 29.0, 16.0)
        - 5.14 * central * bell(height, 17.0, 6.1)
    )
    value += 1.25 * np.sin(0.51 * x + 0.15 * y - 0.24 * z) * np.cos(0.20 * x - 0.15 * y + 0.093 * z)
    flesh = np.array([149.0, 113.0, 96.0]) + value[:, None]
    flesh += 0.216 * np.clip(out - flesh, -17.0, 18.0)
    out += mix[:, None] * (flesh - out)
    rib = P[:, 5] > 0.5
    x, y, z = P[rib, :3].T
    h = P[rib, 6]
    phi = np.arctan2(x - CEN[0], z - CEN[2])
    wales = 2.05 * np.cos(phi * 202.0 + h * 1.1) + 1.18 * np.cos(phi * 124.0 - h * 0.29)
    grain = np.cos(x * 3.77 + y * 2.51 - z * 3.97) + np.sin(z * 1.41 + y * 2.61 + x * 1.31)
    edge = bell(h, 0.142, 0.049) * (4.4 + 6.7 * np.cos(phi * 156.0))
    value = 1.51 * grain + wales + edge - 4.6 * bell(h, 0.08, 0.056) - 9.4 * ease((h - 0.71) / 0.28)
    value += 2.4 * np.cos(phi * 4.0 + 0.97) - 6.3 * np.cos(phi)
    out[rib] = np.array([109.0, 42.0, 49.0]) + value[:, None]
