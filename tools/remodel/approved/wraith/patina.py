"""Dorsal tendons, palm creases and separate nail margins in the existing skin atlas."""

import numpy as np
from pupils.shape import bell, ease
from pupils.tone import mottle

from . import ink


def cuticle(u, v):
    a = np.abs(u - 0.5)
    nail_width = 0.122
    shape = ((a / nail_width) ** 3 + ((v - 0.856) / 0.093) ** 4) ** 0.25
    return ease((1.067 - shape) / 0.21), bell(shape, 1.08, 0.135)


def flesh(data):
    x, y, z, nx, ny, nz, u, v, k, ao = data.T
    fine, p, m = mottle(x, y, z)
    noise = 3.4 * fine + 2.75 * p + 3.34 * m
    dry = np.maximum(-0.32, 0.5 * p + fine * 0.33)
    age = bell(y, 893.0, 31.0)
    side = ease((nx + 0.32) / 0.79)
    streak = bell(y, 930.0, 38.0) * np.sin(0.077 * y + 0.12 * x)
    vein = (
        z
        + 54.0
        + 0.059 * (y - 930.0)
        + 2.39 * np.sin(y * 0.14)
        + 1.46 * np.cos(x * 0.31 + z * 0.18)
    )
    ribs = bell(vein, 0.0, 1.47) + bell(vein - 0.3 * (y - 922.0), 14.0, 1.21) * bell(y, 942.0, 21.0)
    ribs += 0.66 * bell(vein, 39.0, 1.26)
    cords = ribs * side * bell(y, 922.0, 30.0)
    bone = np.cos(2.0 * np.pi * (z + 42.0 + 0.043 * (y - 924.0)) / 22.0)
    lum = (
        noise
        + 4.0 * streak
        + (age + 0.62 * bell(y, 937.0, 21.0)) * bone * 8.1 * side
        + cords * 22.0
    )
    col = np.array([88.0, 78.0, 79.0]) + lum[:, None]
    col += age[:, None] * [3.0, -0.77, 0.61]
    # Narrow dry transverse creases at each knuckle, becoming broader
    # in the weaker web between the thumb and first metacarpal.
    valley = y + 0.21 * z + 2.41 * np.sin(0.087 * z + 0.015 * y)
    fold = bell(valley, 909.0, 1.0) + 0.64 * bell(valley, 905.0, 0.97)
    fold += 0.74 * bell(y - 0.13 * z, 940.0, 1.48) + 0.81 * bell(y, 965.0, 1.07)
    col -= fold[:, None] * (1.0 - 0.51 * side[:, None]) * [24.0, 21.0, 17.0]
    cover = ease((y - 927.0) / 51.0)
    col *= 1.0 - 0.62 * cover[:, None]
    finger = k >= -0.1
    if np.any(finger):
        q = u[finger]
        s = v[finger]
        across = np.cos((q - 0.5) * 2.0 * np.pi)
        line = s + 0.013 * np.sin(11.0 * q) + 0.0047 * p[finger]
        folds = bell(line, 0.39, 0.014) + 0.64 * bell(line, 0.431, 0.011)
        folds += 0.87 * bell(line, 0.683, 0.014) + 0.66 * bell(line, 0.716, 0.01)
        joints = bell(line, 0.4, 0.07) + bell(line, 0.693, 0.047)
        dark = 11.0 * s + 4.7 * ease((s - 0.52) / 0.19) + folds * 21.0
        lit = joints * 8.6 + 2.0 * across + 2.21 * dry[finger]
        rgb = col[finger] + (lit - dark)[:, None]
        nail, rim = cuticle(q, s)
        dirt = ease((s - 0.893) / 0.052)
        ivory = (
            np.array([117.0, 110.0, 108.0])
            + (0.51 * noise[finger] + 3.27 * np.sin(q * 123.0))[:, None]
        )
        ivory += bell(s, 0.801, 0.022)[:, None] * [15.0, 13.0, 11.0]
        ivory *= 1.0 - 0.37 * dirt[:, None]
        rgb = ink.tint(rgb, ivory, nail)
        rgb -= rim[:, None] * [23.0, 20.0, 19.0]
        col[finger] = rgb
    return col * (1.0 - 0.80 * ao[:, None])


def hands(a, fields, ao):
    p = a.parts[7]
    m = len(fields)
    left = dict(TEXCOORD_0=p["TEXCOORD_0"][:m], indices=p["indices"][: len(p["indices"]) // 2])
    data = np.c_[p["POSITION"][:m].astype(float) * 1000.0, p["NORMAL"][:m], fields, ao[:m]]
    pix = ink.raster(left, data, 192, 192, flesh)
    ink.encode(a, 8, pix)
    ink.encode(a, 9, ink.bump(pix, 0.027))


def leather(data):
    from .oxford import lasts

    x, y, z, nx, ny, nz, ao, cord = data.T
    px = x - 130.0 + 0.105 * z - 1.83 * bell(z, -93.0, 31.0)
    a = abs(px)
    last = lasts()
    edge = np.interp(z, last[:, 0], last[:, 3])
    height = y - edge
    g, m, f = mottle(x, y, z)
    wear = 1.8 * g + 1.68 * m + 1.57 * f
    tip = ease((-z - 112.0) / 58.0)
    scratch = bell(z, -174.0 + 0.52 * px, 1.24) + 0.62 * bell(z, -183.0 + 0.41 * px, 1.57)
    polish = tip * (3.7 + 5.47 * ease((f + 0.5) / 0.84) + 5.23 * scratch)
    # Cap seam turns down either side of the vamp, just behind the toe.
    seam = z + 138.0 + 0.007 * px * px
    toe_line = 14.0 * bell(seam, 1.06, 1.49) - 13.0 * bell(seam, -1.0, 1.45)
    toe_line += 9.8 * bell(seam, -4.0, 1.68) * np.maximum(0.0, np.sin(1.22 * x))
    facing = z + 111.0 + 0.016 * (a - 25.0) ** 2 - 0.95 * (a - 21.0)
    flap = (14.0 * bell(facing, 0.0, 1.74) - 12.0 * bell(facing, 2.41, 1.51)) * ease(
        (a - 7.0) / 12.0
    )
    quarter = z - 43.0 + 0.21 * (y - 53.0)
    cuff = -13.0 * bell(quarter, 0.0, 1.72) + 8.9 * bell(quarter, -3.0, 1.54)
    crease = bell(z + 0.39 * a, -117.0, 7.0) * np.sin(1.07 * z + 0.52 * a + 0.14 * f) * 5.5
    crease += 0.86 * sinus(z + 0.43 * a + np.sin(0.18 * x), -121.0, 2.21)
    # Stitch lines flanking the raised laces. Fade under the trousers.
    throat = ease((z + 114.0) / 11.0) * ease((-z - 31.0) / 19.0)
    hem = throat * (
        9.0 * bell(a, 13.0, 2.17) + 9.0 * bell(a, 27.0, 1.58) - 14.0 * bell(a, 10.0, 2.76)
    )
    metal = np.zeros(len(x))
    for at in [-109.0, -88.0, -68.0, -50.0]:
        circle = np.hypot(a - 20.0, z - at)
        metal += 27.0 * bell(circle, 3.0, 1.16) - 18.0 * bell(circle, 0.0, 1.7)
    shine = wear + polish + toe_line + flap + cuff + crease + hem + metal
    color = np.array([32.0, 31.0, 32.0]) + shine[:, None]
    sole = height < 1.6
    distance = height
    # The welt stitch continues over the rounded ends.
    ridge = 12.0 * bell(distance, -0.57, 1.42) - 8.5 * bell(distance, -4.0, 1.25)
    tread = bell(distance, -8.0, 3.0) * np.sin(0.83 * z + 0.025 * y)
    welt = bell(distance, 0.2, 1.12) * np.maximum(0.0, np.cos(1.2 * z))
    rubber = np.array([22.0, 21.0, 22.0]) + (wear + ridge + tread * 2.9 + 14.0 * welt)[:, None]
    heel = bell(y, 6.0, 0.96) + bell(y, 16.0, 1.06) + bell(y, 24.0, 1.07)
    rubber -= heel[:, None] * ease((z - 9.0) / 6.0)[:, None] * 6.22
    color[sole] = rubber[sole]
    darken = 1.0 - 0.64 * ease((y - 87.0) / 42.0)
    color *= darken[:, None]
    braid = cord > 0.5
    if braid.any():
        strands = np.cos(1.41 * x + 0.93 * z + 0.29 * y)
        color[braid] = np.array([41.0, 39.0, 38.0]) + (wear + strands * 4.8)[braid, None]
    return np.maximum(3.0, color * (1.0 - 0.82 * ao[:, None]))


def sinus(x, c, r):
    return 8.3 * bell(x, c - r, r) - 7.2 * bell(x, c + r, r)


def shoes(a, ao):
    p = a.parts[6]
    n = len(p["POSITION"]) // 2
    side = dict(TEXCOORD_0=p["TEXCOORD_0"][:n], indices=p["indices"][: len(p["indices"]) // 2])
    data = np.c_[
        p["POSITION"][:n].astype(float) * 1000.0, p["NORMAL"][:n], ao[:n], np.arange(n) >= 783
    ]
    pix = ink.raster(side, data, 192, 192, leather)
    ink.encode(a, 6, pix)
    ink.encode(a, 7, ink.bump(pix, 0.029))
    mat = a.doc["materials"][a.specs[6]["material"]]["pbrMetallicRoughness"]
    mat["roughnessFactor"] = 0.59
