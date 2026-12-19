"""A single wool atlas. Only the hem dirt and worn tin survive the old projection."""

from io import BytesIO

import numpy as np
from PIL import Image
from pupils.shape import bell, ease
from pupils.tone import LATTICE, mottle
from scipy.ndimage import map_coordinates

from . import ink


def grime(x, y, z, blot, old):
    angle = np.arctan2(x, -z)
    source = 384.0 - np.sign(angle) * (41.0 + 222.0 * abs(angle))
    stripe = ink.sample(old, source, 1012.0 - 0.754 * (y - 267.0))
    warm = np.maximum(0.0, stripe[:, 0] - stripe[:, 2] + 2.0)
    grit = np.maximum(0.0, stripe[:, 0] - 18.5)
    front = (
        (0.31 * warm + 0.89 * grit) * ease((774.0 - y) / 148.0) * ease((1.31 - abs(angle)) / 0.42)
    )
    field = map_coordinates(
        LATTICE, (x * 0.033 + 15.0, y * 0.0075, z * 0.037 - 44.0), order=1, mode="grid-wrap"
    )
    run = map_coordinates(LATTICE, (x * 0.129, y * 0.018, z * 0.146), order=1, mode="grid-wrap")
    water = ease((724.0 - y) / 276.0)
    mud = ease((field + 0.24 * blot + 0.47 * run - 0.24) / 1.6)
    salt = np.clip(0.69 * run + 0.17 * field + 0.29 * blot - 0.40, 0.0, 1.6)
    dust = water * (mud * (2.6 + 16.0 * salt) + salt * 2.75)
    return dust + front * 1.66 + 3.26 * ease((337.0 - y) / 87.0)


def topstitch(d, along):
    cotton = np.maximum(0.0, np.cos(0.93 * along + np.sin(0.021 * along)))
    return (
        -9.0 * bell(d, 0.0, 1.54) + 5.76 * bell(d, 2.4, 1.66) + 8.26 * cotton * bell(d, 4.68, 0.94)
    )


def pigment(data, old):
    x, y, z, nx, ny, nz, ao, lining, rim, label, u, v = data.T
    fine, p, m = mottle(x, y, z)
    i = np.rint(label).astype(int)
    shell = i == 0
    arms = (i == 1) | (i == 2)
    trousers = (i == 3) | (i == 4)
    lapel = (i == 5) | (i == 6)
    pocket = (i == 8) | (i == 9)
    plate = i == 7
    # A dark short nap under discontinuous chalky lint. Thread twist and
    # flecks use world coordinates to avoid UV edges on the shoulder.
    slub = np.sin(x * 1.93 + z * 1.58 + 0.78 * y + 0.34 * m) * np.cos(
        0.86 * x - 0.53 * z - 1.95 * y
    )
    fuzz = 3.03 * fine + 1.47 * p + 1.88 * m + 1.62 * slub
    fuzz += np.maximum(0.0, fine + 0.42 * p - 1.86) ** 2 * 3.47
    shade = -4.7 * trousers - 1.48 * arms + 6.42 * lapel + 1.6 * pocket
    shade += 1.95 * np.sin(0.046 * x + 0.037 * z + 0.004 * y) * ease((1520.0 - y) / 209.0)
    seam = topstitch(abs(x), y) * (z > 40.0) * shell
    # The back collar fold, side seams, two turned cuff bands and hems.
    seam += topstitch(abs(y - 290.0), z + x) * shell
    seam += topstitch(abs(y - 997.0), x + z) * arms
    seam += topstitch(abs(y - 135.0), x + z) * trousers
    seam += topstitch(abs(z - 6.0), y) * trousers * ease((abs(x) - 129.0) / 25.0)
    seam += topstitch(abs(y - (1522.0 + 0.20 * z)), x) * shell * ease((z - 8.0) / 45.0)
    seat = np.minimum(abs(x - 155.0), abs(x + 155.0))
    seam += topstitch(abs(seat), y) * bell(y, 1401.0, 97.0) * arms * ease((y - 1289.0) / 28.0)
    seam += (
        topstitch(abs(abs(x) - 21.0), y)
        * shell
        * ease((-z - 53.0) / 82.0)
        * ease((1201.0 - y) / 341.0)
    )
    edge = np.where(i == 5, u - 1670.0, u - 1858.0)
    seam += topstitch(np.minimum(abs(edge - 13.0), abs(154.0 - edge)), v) * lapel * 0.69
    edge = np.where(i == 8, u - 1847.0, u - 1948.0)
    pocket_edge = np.minimum(np.minimum(edge, 88.0 - edge), np.minimum(v - 904.0, 981.0 - v))
    seam += topstitch(pocket_edge - 4.0, 0.9 * x + y) * pocket
    shade += seam
    shade -= 4.3 * ease((220.0 - y) / 84.0) * trousers
    shade += 6.8 * arms * bell(y, 967.0, 5.0)
    shade += 6.4 * shell * bell(y, 270.0, 5.0)
    shade += 2.6 * lapel * bell(abs(x), 51.0, 19.0)
    color = np.array([21.0, 22.0, 25.0]) + (fuzz + shade)[:, None]
    mask = shell & (y < 800.0)
    if mask.any():
        stains = grime(x[mask], y[mask], z[mask], m[mask], old)
        color[mask] += stains[:, None] * [1.12, 0.91, 0.71]
    # Both torn edges were cut before baking. Their backing, and the
    # thread ends facing the light, follow the sculpt through arm swing.
    fiber = (
        np.array([74.0, 65.0, 58.0]) + (fuzz * 2.27 + 3.0 * np.sin(1.21 * y + 0.47 * z))[:, None]
    )
    backing = (
        np.array([51.0, 45.0, 45.0]) + (fuzz * 1.58 + 2.0 * np.sin(1.18 * z + 0.56 * x))[:, None]
    )
    color = ink.tint(color, backing, ease(lining))
    color = ink.tint(color, fiber, ease(rim) * np.clip(0.48 + 0.24 * m + 0.12 * p, 0.0, 1.0))
    color *= 1.0 - 0.86 * ao[:, None]
    lining = i >= 10
    color[lining] = np.array([6.0, 6.0, 9.0]) + (0.42 * fuzz[lining])[:, None]
    if plate.any():
        face = plate & (abs(u - 1738.0) < 38.2) & (abs(v - 942.0) < 44.2)
        color[plate] = np.array([99.0, 98.0, 103.0]) + fuzz[plate, None] * 2.06
        color[face] = ink.sample(
            old, 383.5 + 0.431 * (u[face] - 1738.0), 289.2 + 0.419 * (v[face] - 942.0)
        )
        color[face] += fuzz[face, None] * 1.17
    return np.maximum(color, 3.0)


def bake(a, labels, ao):
    p = a.parts[1]
    old = np.asarray(Image.open(BytesIO(a.g.image_bytes(4)))).astype(float)
    data = np.c_[
        p["POSITION"].astype(float) * 1000.0,
        p["NORMAL"],
        ao,
        labels,
        p["TEXCOORD_0"] * [2048.0, 1024.0],
    ]
    color = ink.raster(p, data, 2048, 1024, lambda q: pigment(q, old))
    from . import trim

    trim.apply(a, color)
    ink.encode(a, 4, color)
    strength = np.full((1024, 2048), 0.044)
    strength[865:, 1660:1840] = 0.009
    ink.encode(a, 5, ink.bump(color, strength))
