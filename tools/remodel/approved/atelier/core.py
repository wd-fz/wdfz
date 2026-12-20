"""Bind-space fitting with split vertex normals kept across UV islands."""

from collections import Counter

import numpy as np
from finish_mesh import ease, unit
from meshutil import adjacency, vertex_normals, weld
from portrait.condition import constrain
from scipy.sparse.csgraph import connected_components


def ids(part):
    p, t, atlas = weld(part["POSITION"].astype(float) * 1000, part["indices"], 0.0001)
    _, c = connected_components(adjacency(t, len(p)), directed=False)
    return c[atlas]


def island(part, rank=0):
    c = ids(part)
    return c == Counter(c).most_common()[rank][0]


def reshape(part, shape, minimum=0.28):
    """Transport the original authored normal field with the surface."""
    base = part["POSITION"].astype(float) * 1000
    x, f, seam = weld(base, part["indices"], 0.0001)
    y = x.copy()
    y[seam] = shape
    constrain(x, f, y, verbose=False, min_area=minimum, min_cos=minimum)
    q = base + (y - x)[seam]
    a, b = vertex_normals(x, f)[seam], vertex_normals(y, f)[seam]
    axis = np.cross(a, b)
    c = np.einsum("ij,ij->i", a, b)

    def transport(u):
        v = np.cross(axis, u)
        return unit(u + v + np.cross(axis, v) / np.maximum(1.0 + c[:, None], 1.0e-6))

    part["NORMAL"][:] = transport(part["NORMAL"])
    if "TANGENT" in part:
        t = part["TANGENT"][:, :3]
        t[:] = transport(t)
    part["POSITION"][:] = q * 0.001


def band(x, a, b, feather):
    return ease((x - a) / feather) * ease((b - x) / feather)
