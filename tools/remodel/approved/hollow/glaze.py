"""Two corneal domes and both tooth rows share the original eye sheet."""

import numpy as np
from pupils.shape import bell, ease
from wraith.ink import encode, raster, tint

from .expression import canthus
from .grimace import center


def glance(data):
    x, y, z = data.T
    side = np.sign(x)
    u = x - 31.43 * side
    h = y - canthus(x)
    # The outside iris lifts under the upper lid. Keep a fine rim of sclera
    # under the pupil so it reads as a rolled glance instead of a slit.
    dx = u - 4.03 - 0.24 * side
    dy = y - 49.94 - 0.51 * side
    a = np.arctan2(dy, dx)
    r = np.hypot(dx, dy)
    stain = np.sin(1.96 * u + 0.65 * h) * np.cos(0.42 * u - h * 1.1)
    sclera = (
        np.array([63.0, 61.0, 65.0]) + (4.56 * stain - 27.0 * ease((abs(u) - 4.56) / 5.42))[:, None]
    )
    red = bell(abs(u), 9.9, 2.9) * (
        0.64 + 0.35 * np.sin(h * 6.2 + u * 0.481 + np.sin(u * 2.39)) ** 8
    )
    sclera += red[:, None] * [13.0, -7.0, -14.0]
    grain = np.sin(a * 62.0 + 1.2 * r + np.sin(a * 11.0)) + 0.61 * np.sin(a * 85.0 - 0.52 * r)
    iris = (
        np.array([11.0, 11.0, 15.0])
        + (grain * 6.1 + 7.0 * bell(r, 3.56, 1.25) - 18.0 * bell(r, 5.4, 0.68))[:, None]
    )
    pupil = np.array([4.0, 3.0, 5.0]) + 0.14 * iris
    color = tint(sclera, iris, ease((6.09 - r) / 0.92))
    color = tint(color, pupil, ease((2.91 - r) / 0.47))
    lid = 2.67 - 0.013 * u**2
    color *= (1.0 - 0.75 * ease((h - lid + 2.23) / 3.89) - 0.48 * ease((-h - 2.5) / 2.14))[:, None]
    color *= (1.0 - 0.53 * ease((abs(u) - 7.1) / 5.16))[:, None]
    shine = bell(dx, 1.63, 0.44) * bell(dy, -2.22, 0.41) + 0.19 * bell(dx, 1.3, 1.68) * bell(
        dy, -2.26, 0.64
    )
    shine += 0.51 * bell(dx, 2.22, 0.21) * bell(dy, -2.36, 0.35) + 0.17 * bell(
        dx, -3.1, 0.48
    ) * bell(dy, -2.2, 0.92)
    return color + shine[:, None] * [84.0, 93.0, 98.0]


def material(a, i):
    return a.doc["materials"][a.specs[i]["material"]]["pbrMetallicRoughness"]


def crowns(p, pix, arc=center, chalk=False):
    # Each exposed tooth has a different degree of staining and a separate
    # chart, 120px high. Protect the colour transition below the edge bevel.
    v = p["POSITION"].astype(float).reshape(16, 33, 3) * 1000.0
    uv = p["TEXCOORD_0"].reshape(16, 33, 2)
    y, x = np.mgrid[:120, :132]
    u = (x - 65.5) / 56.0
    t = (y - 9.0) / 102.0
    for i, pts in enumerate(v):
        x0 = 9 if i < 8 else 627
        y0 = 4 + 128 * (i % 8)
        sign = 1.0 if i < 8 else -1.0
        a = pts[:, 0]
        b = sign * (pts[:, 1] - arc(a))
        uv[i, :, 0] = (x0 + 9.5 + 112.0 * (a - a.min()) / np.ptp(a)) / 768.0
        uv[i, :, 1] = (y0 + 9.0 + 102.0 * (b - b.min()) / np.ptp(b)) / 1024.0
        index = i % 8
        val = [21, 36, 46, 57, 55, 42, 34, 19, 26, 37, 61, 68, 62, 51, 34, 29][i]
        body = 0.99 - 0.43 * u**2 - 0.64 * ease((t - 0.28) / 0.53)
        scatter = 16.0 * bell(t, 0.14, 0.15) * bell(u, 0.0, 0.71) + 8.0 * bell(
            u, -0.22, 0.23
        ) * bell(t, 0.31, 0.28)
        chip = bell(t, 0.021, 0.055) * (np.sin(u * 17.1 + 2.0 * i) * 0.56 + 0.44)
        stained = bell(u, 0.74 * np.cos(0.89 * i), 0.41) * bell(t, 0.33, 0.21)
        lines = np.sin(32.4 * u + 3.0 * t + np.sin(9.0 * t + i)) + np.sin(
            77.0 * u - 1.41 * t + i * 4.11
        )
        c = val * body + scatter + 2.49 * lines + 14.0 * chip - 17.0 * stained
        rgb = c[..., None] * [1.09, 0.884, 0.591] + stained[..., None] * [12.0, 2.0, -3.0]
        # Small amber leaks at the corners of the lower row.
        if chalk:
            rgb = c[..., None] * [1.05, 1.03, .989] + stained[..., None] * [10., 2., -6.]
            rgb *= .94 if i < 8 else .58
        elif i in (8, 15):
            amber = bell(t, 0.18, 0.21) * ease((u * (1.0 if index == 7 else -1.0) + 0.35) / 0.94)
            rgb += amber[..., None] * [142.0, 67.0, 12.0]
        pix[y0 : y0 + 120, x0 : x0 + 132] = np.maximum(rgb, 3.0)


def paint(a):
    p = a.parts[6]
    pix = raster(p, p["POSITION"].astype(float) * 1000.0, 768, 1024, glance)
    material(a, 6)["roughnessFactor"] = 0.295
    material(a, 11).update(
        baseColorTexture={"index": 2}, baseColorFactor=[1.0, 1.0, 1.0, 1.0], roughnessFactor=0.61
    )
    crowns(a.parts[11], pix)
    material(a, 7).update(
        baseColorTexture={"index": 2}, baseColorFactor=[1.0, 1.0, 1.0, 1.0], roughnessFactor=0.42
    )
    moisture(pix)
    encode(a, 2, pix)


def moisture(pix):
    # The unused strip between the two eye islands. A long thin meniscus
    # and a brighter, heavier bottom bead, with no extra transparent pass.
    y, x = np.mgrid[497:527, 182:593]
    h = (x - 199.0) / 15.0
    cross = (y - 512.0) / 7.0
    rim = bell(h, 21.4, 1.44) * bell(abs(cross), 0.68, 0.29)
    catch = bell(h, 21.1, 0.29) * bell(cross, 0.38, 0.23)
    base = bell(h, 1.68, 0.62) * bell(cross, 0.56, 0.54)
    m = bell(cross, -0.077, 0.08) * (0.56 + 0.34 * np.sin(1.32 * h))
    tint0 = 52.0 + 44.0 * rim + 129.0 * catch + 59.0 * base + 33.0 * m
    rgb = np.array([0.96, 0.91, 0.83]) * tint0[..., None]
    line = (
        6.0
        + bell(x, 574.0, 3.58) * (0.42 + 0.38 * np.sin(0.59 * y) + 0.26 * np.cos(2.26 * y)) * 47.0
    )
    pix[497:527, 182:593] = np.where((x > 547)[..., None], line[..., None], rgb)
