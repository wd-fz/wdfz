"""Feather the jaw into the neck across UV and tangent seams."""

import numpy as np
from scipy.spatial import cKDTree

from atelier.core import band, island
from finish_mesh import ease, unit


def polish(part, centre, eye, earz, hinge, nape):
    # Mirror the strength, never the individual features.
    xyz = part["POSITION"].astype(float) * 1000.0
    x, y, z = xyz.T
    r = abs(x - centre)
    delta = y - eye
    back = z - earz
    n = part["NORMAL"].astype(float)
    exterior = island(part) & (n[:, 0] * np.sign(x - centre) > 0.01)
    cheek = band(delta, -87, 10, 21) * band(back, -104, -9, 21) * ease((r - 36) / 18)
    neck = band(delta, -177, -39, 34) * band(back, -74, 56, 26) * ease((r - 16) / 26)
    upper = band(delta, -6, 124, 19) * ease((r - 57) / 22) * band(back, -104, 75, 18)
    weight = exterior * np.maximum.reduce([hinge * cheek, nape * neck, 0.38 * upper])
    around = np.where(
        exterior & (r > 14) & (delta > -203) & (delta < 144) & (back > -116)
    )[0]
    i = np.where(weight > 0.0)[0]
    if not len(i):
        return
    # Exclude creases whose normals go in the opposite direction.
    distance, nearest = cKDTree(xyz[around]).query(xyz[i], k=min(138, len(around)))
    m = n[around[nearest]]
    align = np.einsum("ik,ijk->ij", n[i], m)
    sigma = 12 + 5 * neck[i]
    share = np.exp(-0.5 * (distance / sigma[:, None]) ** 2) * ease(
        (align - 0.21) / 0.57
    )
    fair = unit(np.einsum("ij,ijk->ik", share, m))
    # The lateral plane of the sternocleidomastoid is inclined very
    # slightly. Retain its turn into the throat underneath the chin.
    c = neck[i] * nape * ease((r[i] - 21) / 19)
    fair[:, 1] += c * 0.76 * (0.06 - fair[:, 1])
    # Keep a convex sweep on the lateral cheek plane. No effect on
    # lids, mouth or pinna. Use the actual surface normals elsewhere.
    slope = np.tanh((back[i] + 39) / 56)
    arc = unit(
        np.column_stack(
            (
                np.sign(x[i] - centre),
                -0.17 + 0.38 * np.tanh((delta[i] + 24) / 32),
                0.80 * slope,
            )
        )
    )
    a = (
        band(back[i], -102.0, -8.0, 27.0)
        * band(delta[i], -81, 9, 28)
        * ease((r[i] - 34) / 20)
    )
    fair = unit(fair + 0.76 * a[:, None] * (arc - fair))
    n[i] = unit(n[i] + weight[i, None] * (unit(fair) - n[i]))
    # Sweep through the zygomatic arch. A flat negative-X cheek
    # should turn towards the nose before it reaches the eye socket.
    face = (
        band(back[i], -101.0, -8.0, 22.0)
        * band(delta[i], -84, 13, 27)
        * ease((r[i] - 33) / 21)
    )
    f = face * ease((abs(n[i, 0]) - 0.41) / 0.36)
    target = np.clip(-0.40 + 0.0036 * (back[i] + 45), -0.66, -0.29)
    n[i, 2] += f * 0.96 * np.minimum(0.0, target - n[i, 2])
    n[i, 1] += f * 0.60 * np.minimum(0.0, -0.093 - n[i, 1])
    n[i] = unit(n[i])
    part["NORMAL"][i] = n[i]
    if "TANGENT" in part:
        t = part["TANGENT"][i, :3]
        part["TANGENT"][i, :3] = unit(t - (t * n[i]).sum(1)[:, None] * n[i])


def retain_folds(part):
    """Reset smoothing that crossed the rims of tiny scars at the temples.

    A continuous field is appropriate on the cheek plane. At an actual
    cut the geometric normal of the ridge has to prevail on both banks.
    """
    from meshutil import vertex_normals, weld

    p = part["POSITION"].astype(float) * 1000.0
    v, t, inv = weld(p, part["indices"], 0.001)
    a, b, c = v[t].transpose(1, 0, 2)
    f = unit(np.cross(b - a, c - a))
    normal = part["NORMAL"].astype(float)
    original = unit(vertex_normals(v, t))
    face = normal[part["indices"]].mean(1)
    q = np.sum(f * unit(face), axis=1)
    centres = v[t].mean(1)
    affected = (
        (centres[:, 1] > 1500.0)
        & (centres[:, 1] < 1580.0)
        & (abs(centres[:, 0]) > 44.0)
    )
    stick = np.zeros(len(v))
    np.maximum.at(stick, t.ravel(), np.repeat(ease((0.46 - q) / 0.37) * affected, 3))
    i = np.flatnonzero(stick[inv] > 0.0)
    new = unit(normal[i] + stick[inv[i], None] * (original[inv[i]] - normal[i]))
    part["NORMAL"][i] = new
    if "TANGENT" in part:
        tangent = part["TANGENT"][i, :3]
        part["TANGENT"][i, :3] = unit(tangent - (tangent * new).sum(1)[:, None] * new)
