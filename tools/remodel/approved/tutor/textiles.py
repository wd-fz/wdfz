"""Cotton at the wrists, broken silk diagonals, charcoal suit trousers."""

from io import BytesIO

import numpy as np
from blank.textiles import pants
from hollow.glaze import material
from PIL import Image
from pupils.shape import bell, ease
from pupils.tone import mottle
from wraith import ink
from wraith.broadcloth import topstitch

from . import chalk, tailor


def cotton(d, grain):
    x, y, z, nx, ny, nz, ao, lining, rim, i, u, v = d.T
    fine, mid, large = grain
    part = np.rint(i).astype(int)
    plain = part == 3
    point = (part == 5) | (part == 6)
    stand = part == 4
    cuff = (part == 11) | (part == 12)
    fiber = np.sin(x * 2.66 + 0.53 * z + 0.11 * mid) * np.cos(y * 2.39 + 0.71 * z + 0.25 * fine)
    bloom = 1.36 * large + mid + 0.56 * fine
    stain = ease((bloom - 0.91) / 1.7)
    dry = ease((-bloom - 1.43) / 1.71)
    speck = 8.23 * fine + 6.4 * mid + 7.44 * large + 4.52 * fiber - 34.1 * stain + 9.54 * dry
    color = np.array([120.1, 117.4, 114.6]) + speck[:, None]
    color += stain[:, None] * [1.9, -3.9, -7.8]
    crease = np.abs(x - 2.38 - 1.41 * np.sin(0.092 * y))
    strip = plain * (topstitch(crease - 10.9, y) * 1.84 + 3.31 * np.sin(0.37 * x))
    shadow = 12.6 * plain + 8.91 * stand + 8.9 * cuff + 7.61 * (1.0 - ny)
    color += (strip - shadow)[:, None]
    border = np.minimum(u - 1873.0, 2041.0 - u)
    edge = np.minimum(border, np.where(part == 5, 642.0 - v, 784.0 - v))
    ridge = topstitch(edge - 5.41, u + v) * point
    roll = bell(y - 0.46 * z, 1484.0 + 3.1 * large, 26.0) * bell(abs(x), 57.0, 14.0)
    ring = topstitch(1014.0 - v, u) + 0.67 * topstitch(1008.0 - v, u)
    # Thin cracks catch chalk, particularly where the collar hinges
    # above the large knot and at the frayed edge of each shirt cuff.
    fold = y + 0.21 * z - 0.17 * x + 1.36 * mid + 0.61 * fine + 1.7 * np.sin(x * 0.6)
    split = fold - np.where(cuff, 897.0 - 0.16 * x, 1399.0 + 0.18 * x)
    branch = split - 0.49 * z + 3.1 * large - 13.2
    wear = bell(split, 0.0, 1.36) + bell(branch, 0.0, 1.13)
    tip = bell(split, 1.97, 1.3) + bell(branch, 1.67, 1.27)
    crack = (1.0 - 0.53 * stain) * (19.31 * tip - 43.19 * wear)
    color += (1.48 * ridge + 1.69 * cuff * ring - 18.1 * roll + crack)[:, None]
    return color


def tie(d, grain):
    x, y, z, nx, ny, nz, ao, lining, rim, i, u, v = d.T
    fine, mid, large = grain
    knot = ease((y - 1391.0) / 3.0)
    angle = y - 0.31 * x - 0.37 * z + 0.39 * mid
    cross = y + 0.39 * x + 0.26 * z + 0.27 * mid
    stripe = np.where(knot, cross, angle)
    twill = 2.81 * np.sin(3.13 * stripe) + 1.38 * np.cos(2.68 * cross + 1.66 * angle)
    bar = 5.62 * np.maximum(0.0, np.cos(0.808 * stripe + 0.061 * mid)) ** 8
    fall = bell(x, -2.1, 4.4) * bell(y, 1383.0, 21.0)
    silk = twill + bar + 4.62 * fine + 3.21 * mid + 2.27 * large + 5.02 * knot - 13.1 * fall
    return np.array([29.0, 27.6, 30.9]) + silk[:, None]


def slacks(d, grain):
    x, y, z, nx, ny, nz, ao, lining, rim, i, u, v = d.T
    fine, mid, large = grain
    col = pants(d, grain) * [0.473, 0.482, 0.534]
    axis = abs(x) - 94.0 + 0.083 * (y - 439.0) + 4.39 * np.sign(x)
    worn = bell(axis, 0.0, 5.67) * bell(y, 488.0, 214.0) * ease((-z - 16.0) / 57.0)
    dust = ease((mid + 0.63 * large + 0.77 * fine - 1.84) / 1.72)
    scuff = bell(y, 244.0 + 0.74 * x + 0.51 * z, 107.0) * ease((-z - 8.0) / 58.0)
    low = ease((344.0 - y) / 147.0)
    turn = bell(y + 0.17 * z, 136.0, 49.0) * ny
    light = 3.76 * worn + dust * (8.8 + 15.0 * scuff + 4.6 * low) + turn * 7.61 + 0.67 * fine
    light += 0.78 * ny + 6.21 * turn + 4.36 * ny * ease((774.0 - y) / 251.0)
    light += 1.74 * large + 0.46 * mid
    return col + light[:, None]


def color(d, pic):
    x, y, z = d[:, :3].T
    grain = mottle(x, y, z)
    part = np.rint(d[:, 9]).astype(int)
    coat = (part <= 2) | (part == 9) | (part == 10) | (part == 13) | (part == 14)
    trousers = (part == 7) | (part == 8)
    silk = part == 15
    result = np.empty((len(d), 3))
    for mask, fn in [
        (coat, chalk.surface),
        (trousers, slacks),
        (silk, tie),
        (~(coat | trousers | silk), cotton),
    ]:
        if not np.any(mask):
            continue
        noise = tuple(field[mask] for field in grain)
        result[mask] = fn(d[mask], noise, pic) if fn is chalk.surface else fn(d[mask], noise)
    shade = np.clip(1.0 - 1.09 * d[:, 6], 0.23, 1.0)
    return np.maximum(2.0, result * shade[:, None])


def bake(a, labels, ao):
    p = a.parts[0]
    old = np.asarray(Image.open(BytesIO(a.g.image_bytes(4)))).astype(float)
    data = np.c_[
        p["POSITION"].astype(float) * 1000.0,
        p["NORMAL"],
        ao,
        labels,
        p["TEXCOORD_0"] * [2048.0, 1024.0],
    ]
    rgb = ink.raster(p, data, 2048, 1024, lambda d: color(d, old))
    tailor.inset(rgb)
    ink.encode(a, 4, rgb)
    strength = np.full((1024, 2048), 0.026)
    strength[496:, 1647:] = 0.014
    ink.encode(a, 5, ink.bump(rgb, strength))
    material(a, 0)["roughnessFactor"] = 0.861
