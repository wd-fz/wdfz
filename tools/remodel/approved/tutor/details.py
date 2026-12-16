"""Dry knuckles, worn nails and creases over the laces of the teacher's shoes."""

import numpy as np
from hollow import finish
from hollow.glaze import material
from pupils.shape import bell, ease
from pupils.tone import mottle
from wraith import patina

from . import stance


def knuckles(data):
    q = data.copy()
    x, y, z, nx, ny, nz, u, v, k, ao = data.T
    # The underlying hand charts are in the original palm frame.
    q[:, 0] += 18.3 + 6.06 * ease((887.0 - y) / 112.0)
    q[:, 1] += 86.8
    q[:, 2] += -0.71 + 13.21 * ease((865.0 - y) / 101.0)
    color = finish.rind(q) * [1.135, 1.078, 1.012]
    nail, edge = patina.cuticle(u, v)
    g, m, b = mottle(x, y, z)
    finger = ease(k + 1.0)
    pad = bell(y, 806.5, 24.1) * ease((nx + 0.041) / 0.81)
    fold = z + 0.17 * y + 0.87 * np.sin(0.73 * y) + 0.77 * m
    cut = bell(fold, 93.0, 0.91) + 0.61 * bell(fold - 0.43 * (y - 809.4), 102.0, 0.86)
    dry = pad * (3.97 * np.sin(0.22 * z + 0.073 * y) + 1.64 * g - 23.93 * cut)
    base = bell(abs(u - 0.5), 0.09, 0.033) * bell(v, 0.879, 0.073)
    blush = pad * bell(z, -40.0, 26.0) * (1.0 - ao)
    chalk = ease((g + 0.91 * m + 0.91 * b - 1.1) / 1.57)
    wear = finger * (8.7 * base - 4.64 * edge - 12.8 * nail + chalk * (2.78 + 8.71 * edge))
    color += (dry + wear + chalk * pad * 11.7)[:, None]
    color += blush[:, None] * [6.3, -3.31, -2.84]
    return np.maximum(2.0, color)


def leather(data):
    x, y, z, nx, ny, nz, ao, laces = data.T
    q = data.copy()
    d = x - stance.SPACING
    k = stance.SPLAY
    q[:, 0] = 130.0 + d * np.cos(k) + (z - 7.0) * np.sin(k)
    q[:, 2] = 7.0 - d * np.sin(k) + (z - 7.0) * np.cos(k)
    col = patina.leather(q)
    u = q[:, 0] - 130.0
    g, m, b = mottle(x, y, z)
    crease = q[:, 2] + 0.19 * u + 1.61 * np.sin(0.071 * u) + 0.47 * b
    crack = bell(crease, -116.3, 1.98) - 0.64 * bell(crease, -112.7, 2.25)
    toe = ease((-q[:, 2] - 68.0) / 79.0) * ease((y - 22.0) / 21.0)
    domed = bell(u, 12.0, 26.0) * bell(z, -172.0, 28.0)
    chalk = (
        bell(u, -18.0, 29.0) * bell(z, -171.7, 19.0) * ease((0.52 * g + m + 0.76 * b - 0.53) / 1.6)
    )
    dust = toe * (11.81 * domed + 26.7 * chalk - 10.12 * crack)
    dust += laces * (3.2 + 1.92 * g + 1.86 * m) - 6.68 * ease((12.0 - y) / 8.0)
    return np.maximum((col + dust[:, None]) * [0.922, 0.918, 0.983], 2.0)


def paint(a, fields, ao):
    finish.paired(a, fields, ao, [(3, 6, leather, 0.026, 0.583), (4, 8, knuckles, 0.024, 0.708)])
    material(a, 1)["baseColorFactor"] = [0.136, 0.128, 0.138, 1.0]
