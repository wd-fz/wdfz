"""Reconstruct the tendons as relief and follow the finger pads through a full curl."""

import numpy as np
from meshutil import adjacency, vertex_normals, weld
from pupils.shape import bell, ease
from scipy.sparse.csgraph import connected_components
from wraith import chart

from .web import spreadskin


def skin(a):
    p = a.parts[0]
    v = p["POSITION"].astype(float) * 1e3
    t = p["indices"].astype(int)
    # The tendon strips from the old sculpt are separate intersecting
    # shells. Keep the continuous surface, bake the ridges in the skin.
    q, f, i = weld(v, t, 0.00021)
    _, g = connected_components(adjacency(f, len(q)))
    group = g == np.argmax(np.bincount(g))
    b = group[i]
    remap = np.cumsum(b) - 1
    indices = remap[t[b[t].all(1)]]
    for k in ("JOINTS_0", "WEIGHTS_0"):
        p[k] = p[k][b]
    normals = vertex_normals(q, f)[i[b]]
    v = v[b]
    x, y, z = v.T
    # A metacarpal ridge for each finger and paired cords on the wrist.
    base = ease((-z - 14.0) / 42.0) * ease((136.0 + z) / 51.0)
    vein = ease((y + 0.22 * z + 12.0) / 14.0)
    raised = np.zeros_like(x)
    for j, (centre, slope) in enumerate(
        [(26.0, -0.21), (1.0, 0.064), (-20.0, 0.26), (-36.0, 0.38)]
    ):
        line = centre + slope * (z + 95.0) + 1.13 * np.sin(0.069 * z + j * 0.62)
        raised += bell(x, line, 3.7) * base
    raised += (
        0.87
        * (bell(x - 7.1 - 0.066 * z, 0.0, 3.08) + bell(x + 9.2 - 0.101 * z, 0.0, 2.16))
        * bell(z, 11.0, 32.0)
    )
    v += normals * (0.561 * raised * vein)[:, None]
    chart.install(p, v, indices, p["TEXCOORD_0"][b], normals)
    spreadskin(p, 0.44, 12)
    return v, indices


def nails(a, d):
    p = a.parts[1]
    q, f, u = d["v"], d["f"], d["u"]
    chart.install(p, q, f, u)
    skin = a.parts[0]
    v = skin["POSITION"].astype(float) * 1e3
    t = skin["indices"][d["contacts"]]
    # Barycentric skinning on the nail bed. The free edge moves with the
    # fingertip rather than rigidly rotating through the nail bed.
    weights = np.zeros((len(v), 21))
    np.add.at(weights, (np.arange(len(v))[:, None], skin["JOINTS_0"]), skin["WEIGHTS_0"])
    tri = v[t]
    o = tri[:, 0]
    side = np.einsum("ni,nij->nj", q - o, np.linalg.pinv(tri[:, 1:] - o[:, None]))
    b = np.c_[1.0 - side.sum(1), side].clip(0.0, 1.0)
    w = np.einsum("ni,nij->nj", b, weights[t])
    ids = np.argsort(-w, axis=1, kind="stable")[:, :4]
    w = np.take_along_axis(w, ids, 1)
    p["JOINTS_0"] = ids.astype(np.uint8)
    p["WEIGHTS_0"] = (w / w.sum(1, keepdims=True)).astype("f")
