"""Chapped knuckles, scuffed leather and worn thread in the original small atlases."""

import numpy as np
from pupils.shape import bell, ease
from wraith import ink, patina

from .glaze import material


def rind(data):
    x, y, z, nx, ny, nz, u, v, k, ao = data.T
    col = patina.flesh(data)
    # A cooler grey on the back of the hand, discoloured near the nails.
    knuckles = ease((nx + 0.34) / 0.78) * bell(y, 893.0, 25.0)
    nail, edge = patina.cuticle(u, v)
    finger = ease(k + 1.0)
    ridge = z + 0.215 * (y - 897.0) + 1.36 * np.cos(0.57 * y) + 0.9 * np.sin(x * 0.55 + y * 0.31)
    branch = bell(ridge, -35.0, 1.14) + bell(ridge + 0.51 * (y - 916.0), -32.0, 0.82) * bell(
        y, 913.0, 18.0
    )
    branch += 0.78 * bell(ridge + 0.27 * (y - 905.0), -66.0, 0.98) * bell(y, 905.0, 36.0)
    ash = col * [0.839, 0.906, 0.976]
    ash += (knuckles * (0.73 + 0.52 * np.sin(0.303 * z)) * (1.0 - ao))[:, None] * [8.0, 8.0, 7.0]
    ash -= (knuckles * branch)[:, None] * [40.0, 37.0, 35.0]
    ash += (finger * nail)[:, None] * [3.0, 0.0, -9.0]
    ash -= (finger * edge)[:, None] * [12.0, 11.0, 10.0]
    return np.maximum(ash, 3.0)


def hide(data):
    x, y, z, nx, ny, nz, ao, cord = data.T
    # Map the raised toe and lowered back to the welt, without lifting
    # any sole seam with the tongue. Dull marks on the rubber tread.
    q = data.copy()
    q[:, 0] -= 22.3 + 7.0 * ease((-z - 18.0) / 165.0)
    q[:, 1] -= 3.41 * bell(y, 19.0, 12.0) * ease((-z - 77.0) / 58.0) * ease(y / 15.0)
    q[:, 1] += 4.37 * ease((z + 52.0) / 66.0) * bell(y, 31.0, 25.0) * ease(y / 19.0)
    col = patina.leather(q)
    crease = bell(z - 0.15 * (x - 146.0), -127.0, 9.34) * np.sin(0.96 * z - 0.081 * x)
    wear = bell(y, 27.0 + 0.24 * (z + 156.0), 1.53) * bell(z, -152.0, 24.0)
    chalk = bell(z, -175.0, 19.0) * np.sin(0.61 * x + 1.6 * z) * bell(y, 41.0, 19.0)
    tread = np.maximum(0.0, np.cos(z * 0.631 + 0.08 * x)) ** 6 * ease((11.0 - y) / 6.0)
    col += (5.7 * crease + 15.0 * wear + 4.3 * chalk - 14.0 * tread)[:, None] * (
        1.0 - cord[:, None]
    )
    return np.maximum(col, 3.0)


def paint(a, fields, occlusion):
    paired(a,fields,occlusion,[(3, 6, hide, 0.025, 0.56), (4, 8, rind, 0.024, 0.67)])
    material(a, 0)["baseColorFactor"] = [0.041, 0.036, 0.034, 1.0]



def paired(a, fields, occlusion, surfaces, hand_index=4):
    """Share the small hand and shoe sheets across both sides of the rig."""
    for idx,image,brush,gain,rough in surfaces:
        p = a.parts[idx]
        n = len(p["POSITION"]) // 2
        side = dict(TEXCOORD_0=p["TEXCOORD_0"][:n], indices=p["indices"][: len(p["indices"]) // 2])
        ao = occlusion[idx].reshape(2, n).mean(0)
        label = [fields, ao] if idx == hand_index else [ao, np.arange(n) >= 783]
        attr = np.column_stack([p["POSITION"][:n].astype(float) * 1000.0, p["NORMAL"][:n], *label])
        rgb = ink.raster(side, attr, 192, 192, brush)
        ink.encode(a, image, rgb)
        ink.encode(a, image + 1, ink.bump(rgb, gain))
        material(a, idx)["roughnessFactor"] = rough
