"""Matte charcoal, mineral flakes and residual lividity on the throat."""

from io import BytesIO

import numpy as np
from hollow.glaze import material
from PIL import Image
from pupils.shape import bell, ease
from pupils.tone import mottle
from wraith.ink import bump, encode, raster, sample, tint

from . import crazing, hair, oval


def stone(x, y, z, grain, pic, tile):
    fine, mid, lump = grain
    # Align both fracture lips to the photographed island, keeping
    # the texture locked to the locally lifted (x, y) profile.
    lo, hi = crazing.traces(x)
    h = y - np.interp(x, *tile[5, :, :2].T) - 0.36
    g = y - np.interp(x, *tile[10, :, :2].T) - 0.371
    blend = ease(h / np.maximum(1.0, h - g))
    pos = lo + h + blend * (hi + g - lo - h)
    pos = y + (pos - y) * ease((y - 3.0) / 20.0) * ease((115.0 - y) / 36.0)
    u = 303.0 - 2.995 * x + 0.23 * mid + 0.154 * fine
    v = 513.0 - 3.17 * pos + 0.21 * lump - 0.33 * fine
    old = sample(pic, u, v)
    dust = 3.8 * fine + 2.65 * mid + 2.17 * lump
    shell = ease((h + 0.14 * mid + 0.18 * fine) / 0.71) * ease((124.0 - y) / 28.0)
    light = bell(x, -19.0, 47.0) * bell(y, 38.0, 94.0)
    base = np.array([19.0, 20.0, 23.0]) + (6.6 * light + dust)[:, None]
    front = ease((z * -1.0 - 31.0) / 32.0) * ease((70.0 - np.abs(x)) / 16.0)
    front *= ease((y + 69.0) / 29.0) * ease((111.0 - y) / 31.0)
    front *= 1.0 - ease((x - 13.0) / 21.0) * ease((-y - 12.0) / 18.0)
    base = tint(base, old * 1.12 + np.array([2.6, 2.8, 3.3]) + 0.76 * dust[:, None], front * 0.94)
    top = ease((x + 58.0) / 19.0) * ease((35.0 - x) / 25.0)
    edges = bell(h, 1.57, 2.93) + bell(g, 1.41, 2.24) * top
    cut = bell(h, -0.39, 0.84) + bell(g, -0.33, 0.87) * top
    # Light catches a few chips only, so the rim does not form a
    # continuous white stripe at 30 or 60 degrees.
    speck = ease((mid + 0.67 * fine + 0.71 * lump - 0.66) / 1.7)
    raw = edges * (6.26 + 43.2 * speck) + shell * (5.83 + 3.41 * mid + 1.96 * fine)
    soft = ease((-z - 45.0) / 28.0) * ease((y - 10.0) / 11.0)
    base += (raw * soft)[:, None] * [0.95, 1.0, 1.05]
    base *= 1.0 - 0.73 * (cut * soft)[:, None]
    return base


def pigment(data, pic, tile):
    x, y, z, nx, ny, nz, ao = data.T
    fine, mid, lump = mottle(x, y, z)
    face = stone(x, y, z, (fine, mid, lump), pic, tile)
    under = bell(y, -62.0, 42.0) * bell(z, -32.0, 28.0)
    dark = ease((-z - 11.0 + 0.31 * y + 1.61 * mid + 0.47 * fine) / 38.0)
    jaw = -62.0 + 0.0039 * x * x + 0.145 * (z + 52.0) + 0.86 * mid
    dark *= ease((y - jaw + 7.0) / 17.0) * ease((y + 73.0 + 0.16 * (-z - 56.0)) / 12.0)
    dark = np.maximum(dark, ease((-z - 69.0) / 12.0))
    # Smudges course down behind the jaw and across the exposed neck.
    field = z - 0.36 * (y + 70.0) + 0.84 * mid + 2.77 * lump
    cord = bell(field, -0.73, 4.8) - 0.7 * bell(field, 9.4, 5.74)
    stain = bell(field, 29.0, 5.1) + 0.63 * bell(field, 37.0, 2.0)
    veins = np.sin(0.28 * z - 0.127 * y + 0.38 * lump + 0.2 * mid + 1.11 * nx)
    grain = 5.77 * fine + 5.31 * mid + 6.61 * lump + 7.14 * cord - 14.8 * stain - 11.7 * veins**12
    throat = np.array([86.0, 77.0, 74.0]) + (grain - 27.0 * under)[:, None]
    a = np.abs(x)
    auricle = (
        ease((a - 65.0) / 9.0)
        * ease((z + 29.0) / 19.0)
        * ease((37.0 - z) / 17.0)
        * ease((70.0 - y) / 31.0)
    )
    inner = bell(y, 28.0, 9.2) * bell(z, 2.0, 7.7)
    ear = np.array([71.0, 61.0, 63.0]) + (grain * 0.71 - 33.0 * inner + 11.0 * ny)[:, None]
    shade = tint(throat, ear, auricle)
    full = tint(shade, face, dark)
    # Continue the root shadows onto the skin below the actual
    # hairline. Fork the shorter hairs at the back and ear.
    a = np.arctan2(x, 6.0 - z)
    edge = hair.hairline(a)
    lock = a + 0.072 * np.sin(5.0 * a + 0.061 * y) * np.sin(2.0 * a - 0.012 * y)
    wisps = np.sin(29.0 * lock + 1.0) + 1.17 * np.sin(49.0 * lock + 0.8)
    tips = 0.76 * np.sin(137.0 * lock - 2.1) + 0.93 * np.cos(235.0 * lock + 0.86 * wisps)
    dist = y - edge + (3.93 * wisps + 4.35 * tips) + 1.17 * mid
    roots = ease((dist + 22.0) / 23.0)
    roots *= ease((y + 62.0) / 36.0)
    full *= 1.0 - 0.35 * ease((y - 58.0) / 56.0)[:, None]
    full = tint(
        full,
        np.array([14.0, 14.0, 17.0])
        + (3.62 * fine + 1.47 * mid + 1.94 * wisps + 1.22 * tips)[:, None],
        roots,
    )
    collar = ease((-y - 101.0) / 35.0)
    full *= 1.0 - 0.51 * collar[:, None]
    return np.maximum(2.0, full * np.maximum(0.17, 1.0 - 1.03 * ao[:, None]))


def paint(a, ao):
    p = a.parts[5]
    attr = np.column_stack([p["POSITION"].astype(float) * 1000.0, p["NORMAL"], ao])
    pic = np.array(Image.open(BytesIO(a.g.image_bytes(0)))).astype(float)
    tile = crazing.slab(oval.surface())
    pix = raster(p, attr, 1024, 1024, lambda d: pigment(d, pic, tile))
    encode(a, 0, pix)
    gain = np.full((1024, 1024), 0.029)
    gain[:, 712:] = 0.018
    encode(a, 1, bump(pix, gain))
    material(a, 5)["roughnessFactor"] = 0.766
    material(a, 6).update(baseColorFactor=[0.083, 0.085, 0.096, 1.0], roughnessFactor=0.63)
