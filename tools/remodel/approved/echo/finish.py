"""Faded canvas and chalk caught under each nail in the pupil's small charts."""

import numpy as np
from hollow import finish
from hollow.glaze import material
from pupils.shape import bell, ease
from pupils.tone import mottle
from wraith import ink, oxford, patina

from . import step


def skin(data):
    x, y, z, nx, _ny, _nz, u, v, k, ao = data.T
    # Place the tendons and branching creases back on the small metacarpals.
    q = data.copy()
    q[:, 1] = 929.0 + (y - 869.0) / 0.915
    low = ease((950.0 - q[:, 1] - 52.83) / 101.0)
    q[:, 0] = (
        226.0 + ((x - 196.7 - 4.7 * ease((q[:, 1] - 811.0) / 99.0)) / 0.906 - low * 4.83) / 0.953
    )
    q[:, 1] += 52.83
    q[:, 2] = (z + 27.4) / 0.933 - 28.8 + 2.1 + low * 13.22
    ash = finish.rind(q) * [0.961, 0.967, 0.972]
    nail, lip = patina.cuticle(u, v)
    fine, med, big = mottle(x, y, z)
    finger = ease(k + 1.0)
    side = ease((nx - 0.17) / 0.71)
    chalk = ease((med + 0.74 * big + 0.49 * fine - 1.19) / 0.78)
    ash += finger[:, None] * (
        (7.71 * chalk - 6.78 * lip - 8.9 * ease((v - 0.7) / 0.26))[:, None]
        - nail[:, None] * [3.85, 1.43, 2.31]
    )
    pore = bell(y, 792.0, 28.6) * side * (2.91 * fine + 10.13 * chalk)
    joint = finger * bell(v, 0.413, 0.039) * bell(abs(u - 0.51), 0.12, 0.24)
    ash += pore[:, None] * (1.0 - ao[:, None]) + joint[:, None] * [5.0, 0.3, 1.8]
    return np.maximum(2.0, ash)


def canvas(data):
    x, y, z, _nx, _ny, _nz, ao, cord = data.T
    # Work relative to the toe, so the rubber rim and eyelets are not
    # displaced by the small splay applied when sewing on the legs.
    delta = x - step.SPACING
    c, s = np.cos(step.SPLAY), np.sin(step.SPLAY)
    depth = 6.0 + ((z - 2.0) * c - delta * s) / step.LENGTH
    lat = (delta * c + (z - 2.0) * s) / 0.899
    across = lat + 0.105 * depth
    a = abs(across)
    last = oxford.lasts()
    edge = step.sole(depth)[3]
    edge += (
        2.91
        + 2.81 * ease((-depth - 99.0) / 69.0)
        - 2.8 * bell(depth, -11.0, 21.0) * bell(y, 22.0, 11.71)
    )
    h = y - edge
    q = data.copy()
    q[:, 0] = lat + 130.0
    q[:, 2] = depth
    q[:, 1] -= edge - np.interp(depth, last[:, 0], last[:, 3])
    q[:, 6] = 0.0
    marks = patina.leather(q).mean(1) - np.where(cord > 0.5, 41.0, np.where(h < 1.6, 22.0, 32.0))
    g, m, b = mottle(lat, y, depth)
    dust = b + 0.57 * m + 0.29 * g
    toe = bell(depth, -167.0, 32.0)
    mud = ease((dust - 0.69) / 1.47) * (1.0 + 0.31 * toe)
    stitch = bell(h, 4.0, 1.31) - bell(h, 6.7, 1.44)
    rib = np.maximum(0.0, np.cos(0.85 * depth + 0.24 * y)) ** 8 * ease((-h - 3.0) / 9.0)
    gravel = 6.27 * b + 3.19 * m + 4.37 * g - 25.26 * mud
    rubber = (
        np.array([93.0, 89.0, 82.0]) + (gravel - 14.0 * rib - 8.52 * bell(h, -6.1, 1.28))[:, None]
    )
    vamp = depth + 98.0 - 0.64 * y - 0.26 * a
    quarter = depth - 27.0 + 0.86 * y
    panel = (
        bell(vamp, 0.0, 1.42)
        - bell(vamp, 2.2, 1.61)
        + bell(quarter, 1.0, 1.44)
        - bell(quarter, -2.7, 1.51)
    )
    stitch += ease((a - 20.0) / 19.0) * panel
    line = bell(h, 11.0 + 0.12 * depth, 2.17) * bell(depth, 16.0, 43.0)
    fold = bell(depth, -126.0, 8.1) * np.sin(0.82 * depth + 0.24 * across)
    canvas = (
        np.array([111.0, 106.0, 99.0])
        + (gravel + 14.0 * stitch + 6.13 * fold - 15.7 * line)[:, None]
    )
    col = ink.tint(rubber, canvas, ease((h + 0.96) / 3.6))
    col = ink.tint(col, np.array([138.0, 132.0, 121.0]) + (0.59 * gravel)[:, None], cord)
    fade = 1.0 - 0.68 * ease((y - 81.0) / 44.0) * (1.0 - cord)
    return np.maximum(
        2.0, (col + 1.41 * marks[:, None]) * fade[:, None] * (1.0 - 0.93 * ao[:, None])
    )


def paint(a, fields, ao):
    finish.paired(
        a, fields, ao, [(2, 6, canvas, 0.024, 0.836), (3, 8, skin, 0.025, 0.71)], hand_index=3
    )
    material(a, 0)["baseColorFactor"] = [0.21, 0.183, 0.159, 1.0]
