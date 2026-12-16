"""Develop the cotton and trousers; pack the complete cloth sheet."""

from io import BytesIO

import numpy as np
from hollow.glaze import material
from PIL import Image
from pupils.shape import bell, ease
from pupils.tone import mottle
from wraith import ink
from wraith.broadcloth import topstitch

from . import horn, wool


def cotton(d, grain):
    x, y, z, nx, ny, nz, ao, lining, rim, i, u, v = d.T
    fine, mid, large = grain
    part = np.rint(i).astype(int)
    cuff = part == 9
    point = (part == 5) | (part == 6)
    tail = part == 10
    stand = part == 4
    plain = part == 3
    fiber = np.sin(x * 2.66 + 0.53 * z + 0.11 * mid) * np.cos(y * 2.39 + 0.71 * z + 0.25 * fine)
    mildew = 1.82 * large + mid + 0.56 * fine
    specks = ease((mildew - 1.21) / 1.8)
    stain = 9.13 * fine + 6.95 * mid + 6.82 * large + 4.2 * fiber
    stain -= 29.3 * specks
    color = np.array([111.0, 110.0, 108.0]) + stain[:, None]
    crease = np.abs(x - 2.38 - 1.41 * np.sin(0.092 * y))
    strip = plain * (topstitch(crease - 10.9, y) * 1.84 + 3.31 * np.sin(0.37 * x))
    cotton_shadow = 13.0 * plain + 12.0 * stand + 27.0 * tail + 6.7 * (1.0 - ny)
    color += (strip - cotton_shadow)[:, None]
    border = np.minimum(u - 1873.0, 2041.0 - u)
    stitch = np.minimum(border, np.where(part == 5, 642.0 - v, 784.0 - v))
    ridge = topstitch(stitch - 6.1, u + v) * point
    color += (1.63 * ridge)[:, None]
    color[stand] *= [0.964, 0.957, 0.971]
    # The front edge of the cotton folds back just above its button.
    fold = ease((10.0 - abs(x) + 0.76 * mid) / 9.0) * bell(y, 1473.0, 18.0)
    color -= (28.0 * fold * stand + 19.0 * plain * bell(y, 1478.0 + 0.07 * z, 31.0))[:, None]
    # Strained cotton at the left wrist. Two angled fractures leave
    # grey flakes and reveal a darker crease along the inside fold.
    q = y + 0.32 * z - 0.1 * x + 1.5 * mid + 0.53 * fine
    break0 = q - 921.0 + 0.33 * z
    break1 = x - 0.69 * z + 0.96 * mid + 0.87 * large + 0.29 * y - 98.0
    fold = bell(break0, 0.0, 1.91) + bell(break1, 0.0, 1.37)
    dry = bell(break0, 2.26, 1.1) + bell(break1, 2.08, 1.34)
    dust = cuff * (26.7 * dry - 71.0 * fold - 16.12 + 2.21 * stain * 0.28)
    color += dust[:, None]
    color *= 1.0 - 0.44 * ease((y - 926.0) / 23.0)[:, None] * tail[:, None]
    return color


def pants(d, grain):
    x, y, z, nx, ny, nz, ao, lining, rim, i, u, v = d.T
    fine, mid, blot = grain
    side = np.where(i < 7.5, 1.0, -1.0)
    axis = abs(x) - 87.0
    twill = np.sin(0.93 * x - 0.77 * y + 1.13 * z + 0.07 * blot)
    knee = bell(y, 502.0 + 0.36 * z, 61.0)
    front = ease((-z - 13.0) / 55.0)
    light = front * knee * 5.39 + bell(abs(x), 62.0, 67.0) * bell(y, 789.0, 76.0) * 3.32
    lint = ease((mid * 1.03 + 0.69 * blot + 0.66 * fine - 1.54) / 1.36)
    grain = 3.13 * fine + 1.93 * mid + 1.89 * blot + 1.57 * twill + 8.4 * lint
    pocket = abs(x) - 125.0 + 0.49 * (y - 895.0) + 0.16 * z
    stitch = topstitch(pocket, y) * bell(y, 878.0, 54.0) * front
    outseam = topstitch(z - 1.93 * np.sin(y * 0.031) + 0.12 * axis - 13.0, y) * ease(
        (axis - 32.0) / 27.0
    )
    tone = 33.06 + 0.72 * (outseam + stitch) + light + grain
    # A soft diagonal scuff follows the press mark below the knees.
    c = y + 0.34 * axis + z * 0.39 - 311.0 - side * 52.0
    press = bell(axis, 2.6 * np.sin(0.041 * y + side), 4.3) * bell(y, 440.0, 177.0)
    wear = bell(c, 3.46 * mid, 23.0) * front * (1.7 + 3.86 * lint + 1.44 * blot)
    tone += wear + 3.3 * press
    # The nap wears through first on the raised ridges. Carry the
    # diagonal from under the seat across the outside of each leg.
    back = ease((z - 9.0) / 55.0) * bell(y, 640.0, 119.0)
    pull = y - 0.61 * (axis + 3.0) + 7.0 * side
    fold = pull + 1.14 * (axis - 6.0) - 9.6 * side
    worn = bell(pull, 658.0, 18.0) - bell(pull, 690.0, 19.0)
    worn += bell(fold, 594.0, 18.0) - 0.74 * bell(fold, 626.0, 21.0)
    tone += back * ((7.5 + 3.63 * lint) * worn + 4.78 * ny)
    tone += front * (bell(pull, 724.0, 24.0) - bell(pull, 686.0, 19.0)) * 5.3
    tone += ease((353.0 - y) / 107.0) * (ny * 8.65 + 2.12 * blot)
    mud = ease((226.0 - y + 9.64 * blot) / 106.0)
    tone += mud * (4.51 * lint + 2.46 * blot - 3.61)
    return tone[:, None] + [0.41, 0.22, 2.84]


def color(data, pic):
    x, y, z, nx, ny, nz, ao, lining, rim, i, u, v = data.T
    grain = mottle(x, y, z)
    category = np.rint(i).astype(int)
    shell = category < 3
    grey = (category == 7) | (category == 8)
    out = np.empty((len(data), 3))
    for mask, brush in [(shell, wool.jersey), (grey, pants), (~(shell | grey), cotton)]:
        if np.any(mask):
            noise = tuple(field[mask] for field in grain)
            out[mask] = (
                brush(data[mask], noise, pic) if brush is wool.jersey else brush(data[mask], noise)
            )
    shadow = np.clip(1.0 - ao * 1.08, 0.22, 1.0)
    return np.maximum(2.6, out * shadow[:, None])


def bake(a, labels, ao):
    p = a.parts[0]
    old = np.asarray(Image.open(BytesIO(a.g.image_bytes(3)))).astype(float)
    data = np.c_[
        p["POSITION"].astype(float) * 1000.0,
        p["NORMAL"],
        ao,
        labels,
        p["TEXCOORD_0"] * [2048.0, 1024.0],
    ]
    pix = ink.raster(p, data, 2048, 1024, lambda d: color(d, old))
    horn.inset(pix)
    ink.encode(a, 3, pix)
    gain = np.full((1024, 2048), 0.043)
    gain[496:, 1647:] = 0.021
    ink.encode(a, 4, ink.bump(pix, gain))
    material(a, 0)["roughnessFactor"] = 0.844
