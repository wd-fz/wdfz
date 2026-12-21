"""A single set of UVs for wet cotton, bruised hems and pressed buttons."""

from io import BytesIO

import numpy as np
from PIL import Image
from pupils.shape import bell, ease
from pupils.tone import LATTICE, mottle
from scipy.ndimage import map_coordinates
from wraith import ink
from wraith.broadcloth import topstitch

from .buttons import HORN
from .glaze import material


def scratches(old, x, y, z, blot):
    # Re-register the chalk/paint spatters. Do not transfer the shoulders,
    # lapels, old studs, seams or old projected lighting to the new coat.
    theta = np.arctan2(x, -z)
    u = 384.0 + 119.69 * theta
    v = 1598.0 - y
    p = ink.sample(old, u, v)
    mask = ease((1.22 - abs(theta)) / 0.42) * ease((1366.0 - y) / 55.0)
    mask *= ease((abs(x) - 19.0) / 9.0) + ease((837.0 - y) / 78.0) * ease((28.0 - abs(x)) / 9.0)
    mask *= ease((y - 602.0) / 15.0)
    flecks = np.maximum(0.0, p.mean(1) - 22.3) * mask
    # Vary the scale and the direction of dry streaks with gravity.
    trail = map_coordinates(LATTICE, (x * 0.041, y * 0.0076, z * 0.038), order=1, mode="grid-wrap")
    chip = map_coordinates(LATTICE, (x * 0.24, y * 0.047, z * 0.22), order=1, mode="grid-wrap")
    grime = np.clip(0.91 * trail + 0.21 * blot - 0.27, 0.0, 1.12)
    grit = np.maximum(0.76 * chip + 0.41 * blot - 0.44, 0.0) ** 1.27
    fall = 1.3 * ease((848.0 - y) / 274.0) + 0.86 * ease((z - 44.0) / 54.0) + 0.24
    wear = fall * grime * (3.41 + 8.32 * grit)
    # Patchy speckling down the back and across the lower skirt.
    back = ease((z - 46.0) / 39.0)
    broad = bell(y, 1336.0, 125.0) * bell(x, -8.0, 106.0) + 0.76 * bell(y, 1074.0, 59.0) * bell(
        x, -64.0, 72.0
    )
    white = (
        back * broad * (3.85 * grime + 11.36 * np.maximum(0.0, chip + blot * 0.58 - 0.89) ** 1.57)
    )
    return flecks * 1.34 + wear * 1.31 + white


def edge(u, v, w, h):
    return np.minimum(np.minimum(u, w - u), np.minimum(v, h - v))


def twill(data, old):
    x, y, z, nx, ny, nz, ao, lining, fray, tag, u, v = data.T
    label = np.rint(tag).astype(int)
    body = label == 0
    sleeve = (label == 1) | (label == 2)
    pants = (label == 3) | (label == 4)
    shirt = ((label >= 5) & (label <= 7)) | (label >= 17)
    lapel = (label == 9) | (label == 10)
    pocket = (label == 11) | (label == 12)
    wrist = (label == 13) | (label == 14)
    tab = (label == 15) | (label == 16)
    fine, p, blot = mottle(x, y, z)
    thread = np.sin(x * 1.93 + z * 1.37 + 0.77 * y + 0.46 * blot) * np.cos(
        0.7 * x - 0.55 * z - 1.75 * y
    )
    fuzz = 2.68 * fine + 1.37 * p + 1.42 * blot + 1.76 * thread
    fuzz += 3.72 * np.maximum(0.0, fine + 0.4 * p - 1.97) ** 2
    color = 19.8 + fuzz + 1.31 * np.sin(0.046 * x + 0.032 * z + 0.008 * y)
    color -= 0.71 * sleeve + 2.47 * pants + 1.56 * shirt + 4.68 * (label == 8)
    color += 8.16 * lapel + 1.68 * pocket + 1.42 * wrist + 3.56 * tab
    fore = ease((-z - 51.0) / 62.0)
    # A narrow shadow under the wrap running behind all four buttons.
    flap = x - 25.37 + 4.47 * np.sin(y * 0.01) + 2.88 * ease((y - 1189.0) / 96.0)
    facing = fore * body * ease((1342.0 - y) / 56.0)
    seam = topstitch(abs(flap), y) * facing
    seam += (8.4 * bell(flap, -3.22, 2.74) - 12.0 * bell(flap, 2.53, 3.62)) * facing
    seam += topstitch(abs(x), y) * body * ease((z - 47.0) / 69.0)
    seam += topstitch(abs(y - 617.0 + 1.32 * np.cos(0.039 * x - 0.04 * z)), z + x) * body
    seam += topstitch(abs(z + 2.0), y) * body * ease((abs(x) - 117.0) / 38.0)
    seam += topstitch(abs(y - 988.0), x + z) * sleeve
    seam += topstitch(abs(y - 135.0), x + z) * pants
    seam += topstitch(abs(z - 4.0), y) * pants * ease((abs(x) - 134.0) / 36.0)
    seam += topstitch(abs(y - 1521.0 - 0.21 * z), x) * body * ease((z - 7.0) / 48.0)
    seam += topstitch(abs(abs(x) - 12.8), y) * (label == 5)
    # Offset the stitched hems in atlas space for irregular pieces.
    edge0 = edge(u - np.where(label == 9, 1651.0, 1846.0), v - 501.0, 176.0, 252.0)
    seam += topstitch(abs(edge0 - 6.61), v + 0.32 * u) * lapel * 0.83
    edge1 = edge(u - np.where(label == 11, 210.0, 785.0), v - 107.0, 57.0, 190.0)
    seam += topstitch(abs(edge1 - 4.14), 0.86 * x + y) * pocket
    edge2 = edge(u - 1845.0, v - np.where(label == 13, 876.0, 948.0), 169.0, 55.0)
    seam += topstitch(abs(edge2 - 4.61), 0.73 * x + z + y) * wrist
    edge3 = edge(u - np.where(label == 15, 278.0, 855.0), v - 109.0, 34.0, 97.0)
    seam += topstitch(abs(edge3 - 3.16), x - z) * tab
    color += seam
    color += sleeve * bell(y, 967.0, 4.0) * 6.7 + body * bell(y, 599.0, 6.21) * 6.0
    color += lapel * bell(edge0, 1.0, 2.41) * 10.0 + pocket * bell(edge1, 1.0, 2.26) * 5.0
    color += 3.56 * bell(flap, 0.0, 24.0) * body * fore
    color -= 3.84 * ease((213.0 - y) / 88.0) * pants
    depth = np.minimum(edge0, 32.0) * lapel
    color += lapel * (8.6 * bell(depth, 4.0, 2.86) + 4.0 * bell(v, 545.0, 32.0))
    color += 2.21 * tab
    # Fine pale lint on the pressed shoulder and the ridge of the collar.
    weathered = (lapel | tab | wrist) * np.maximum(0.0, 0.52 * fine + 0.81 * blot + 0.38 * p - 0.82)
    color += 7.73 * weathered
    color -= body * ease((y - 1431.0) / 117.0) * ease((0.3 - nz) / 1.0) * 3.24
    color += (
        body * ease((y - 1489.0) / 86.0) * ease((nz + 0.07) / 0.53) * bell(y, 1546.0, 17.0) * 6.22
    )
    color -= body * fore * bell(abs(x), 56.0, 24.0) * bell(y, 1433.0, 107.0) * 6.67
    weather = np.zeros_like(color)
    weather[body] = scratches(old, x[body], y[body], z[body], blot[body])
    rgb = color[:, None] + np.array([-1.2, -0.76, 1.4]) + weather[:, None] * [1.0, 0.93, 0.86]
    grime = (
        bell(y, 994.0, 41.0) * sleeve + bell(y, 889.0, 67.0) * pocket + 0.57 * lapel + 0.7 * wrist
    )
    rgb += (grime * np.maximum(0.0, blot + 0.47 * fine - 0.29))[:, None] * [5.0, 4.42, 3.14]
    backing = (
        np.array([46.0, 39.0, 36.0]) + (fuzz * 1.58 + 2.13 * np.sin(0.91 * y + 0.54 * z))[:, None]
    )
    rgb = ink.tint(rgb, backing, ease(lining))
    raw = np.array([67.0, 59.0, 51.0]) + (fuzz * 2.3 + 3.3 * np.sin(1.21 * y + 0.47 * z))[:, None]
    rgb = ink.tint(rgb, raw, ease(fray) * np.clip(0.46 + 0.23 * blot + 0.057 * fine, 0.0, 1.0))
    rgb *= 1.0 - 0.83 * ao[:, None]
    roll = label == 8
    r = np.hypot((u[roll] - 296.0) / 20.0, (v[roll] - 288.0) / 13.0)
    turn = 5.74 + 10.46 * ease((r - 0.32) / 0.48) + 8.6 * bell(r, 0.807, 0.065)
    ridge = (turn + 1.43 * fuzz[roll]) * (1.0 - 0.66 * ao[roll])
    rgb[roll] = ridge[:, None] + [0.0, 0.18, 1.93]
    return np.maximum(rgb, 3.0)


def horn(rgb):
    for k, (cx, cy) in enumerate(HORN):
        y, x = np.mgrid[-19:19, -19:19] + 0.5
        r = np.hypot(x, y)
        a = np.arctan2(y, x)
        edge = bell(r, 11.1, 1.23)
        rim = bell(r, 8.97, 0.83)
        grain = 2.55 * np.sin(r * 1.53 + 0.59 * np.sin(a * 4.0 + k)) + 1.62 * np.cos(
            0.66 * x + 1.14 * y
        )
        hole = bell(np.hypot(abs(x) - 3.0, abs(y) - 2.7), 0.0, 1.69)
        stitch = bell(x, 0.0, 2.24) * bell(abs(y) - 0.17 * x, 2.61, 1.21)
        lum = 22.1 + grain + 18.0 * edge - 12.6 * rim - 24.0 * hole + 18.0 * stitch
        lum -= 8.0 * ease((r - 13.0) / 3.0)
        rgb[int(cy) - 19 : int(cy) + 19, int(cx) - 19 : int(cx) + 19] = np.maximum(3.0, lum)[
            ..., None
        ] + [0.0, 0.42, 2.16]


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
    pix = ink.raster(p, data, 2048, 1024, lambda d: twill(d, old))
    horn(pix)
    ink.encode(a, 4, pix)
    ink.encode(a, 5, ink.bump(pix, 0.041))
    material(a, 1)["roughnessFactor"] = 0.762
    material(a, 2).update(
        baseColorTexture={"index": 4}, baseColorFactor=[1.0, 1.0, 1.0, 1.0], roughnessFactor=0.41
    )
