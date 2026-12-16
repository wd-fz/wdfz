"""Blue-black nails, hard creases at the vamp, chalk in the eyelets."""

import numpy as np
from hollow import finish
from hollow.glaze import material
from pupils.shape import bell, ease
from wraith import patina

from . import stance


def knuckles(data):
    q = data.copy()
    q[:, 0] += 28.0
    q[:, 1] += 52.4
    q[:, 2] += 2.1 + 13.22 * ease((899.0 - data[:, 1]) / 101.0)
    x, y, z, nx, ny, nz, u, v, k, ao = q.T
    base = finish.rind(q)
    pad = bell(y, 899.0, 29.0) * ease((nx - 0.02) / 0.75)
    fissure = x + 0.17 * y - 0.53 * z + 1.51 * np.sin(0.23 * z + 0.64 * y)
    cut = bell(fissure, 407.0, 1.11) + 0.72 * bell(fissure - 0.54 * (y - 927.0), 416.0, 0.86)
    nail, _ = patina.cuticle(u, v)
    base += (pad * (2.72 * np.sin(0.63 * y + 0.17 * z) - 33.0 * cut))[:, None]
    base += nail[:, None] * ease(k + 1.0)[:, None] * [2.22, 1.91, 5.37]
    return np.maximum(2.0, base * [1.023, 1.039, 0.928])


def leather(data):
    q = data.copy()
    x, y, z, nx, ny, nz, ao, laces = data.T
    d = x - stance.SPACING
    k = stance.SPLAY
    q[:, 0] = 130.0 + d * np.cos(k) + (z - 7.0) * np.sin(k)
    q[:, 2] = 7.0 - d * np.sin(k) + (z - 7.0) * np.cos(k)
    col = patina.leather(q)
    toe = ease((-z - 69.0) / 88.0) * ease((y - 25.0) / 17.0)
    cross = z + 0.28 * d - 1.63 * np.sin(0.071 * x)
    welt = bell(cross, -112.0, 2.4) - 0.74 * bell(cross, -117.0, 2.79)
    wet = bell(d, 10.0, 22.0) * bell(z, -171.0, 22.0)
    col += (toe * (12.0 * welt + wet * 9.51) + laces * 4.51)[:, None]
    return np.maximum(col * [0.945, 0.931, 0.949], 2.0)


def paint(a, fields, ao):
    finish.paired(a, fields, ao, [(3, 5, leather, 0.026, 0.612), (4, 7, knuckles, 0.026, 0.715)])
    material(a, 1)["baseColorFactor"] = [0.108, 0.097, 0.104, 1.0]
