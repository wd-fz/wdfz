"""Sweat under the overgrown fringe, dusty grey skin and dry raised fissures."""

from io import BytesIO

import numpy as np
from hollow.craquelure import relief, trace
from hollow.glaze import material
from PIL import Image
from pupils.shape import bell, ease
from pupils.tone import mottle
from scipy.ndimage import gaussian_filter
from wraith.ink import bump, encode, raster, sample, tint

from . import dry, face, lips


def orbits(c, x, y, f, noise):
    fine, mid, large = noise
    a = abs(x)
    d = a - 31.75
    h = y - face.lid(x)
    area = f * bell(d, 0.0, 19.4)
    dryline = h + 4.82 - 0.018 * d * d + 0.16 * mid
    lash = h - 3.75 + 0.0152 * d * d
    bag = bell(h, -4.23, 12.28) * area
    c = tint(c, c * [0.47, 0.36, 0.415], bag)
    top = bell(lash, 1.41, 2.31) * area
    c *= 1.0 - (0.64 * top + 0.31 * bell(lash, 6.34, 2.07) * area)[:, None]
    rim = area * bell(dryline, -0.77, 1.43) * ease((14.8 - abs(d)) / 5.86)
    c += rim[:, None] * [39.0, 7.0, 9.0]
    fold = bell(dryline, -3.73, 1.31) + 0.73 * bell(dryline, -7.18, 1.08)
    roll = bell(dryline, -2.67, 0.91) + 0.48 * bell(dryline, -5.87, 1.37)
    c += (area * (11.2 * roll - 15.34 * fold) + rim * 34.0 * ease((fine - 0.71) / 1.4))[:, None]
    # The brows dive into the central crease. The heavier eyebrow
    # ends in separate wet dark strokes on the outside of the lid.
    b = y - face.brow(x) - 0.48 * mid - 0.41 * large
    blade = ease((a - 6.3 + 0.28 * b) / 7.65) * ease((57.7 - a) / 15.3)
    arc = bell(b, -2.11, 6.76 - 0.091 * (a - 23.0)) * f * blade
    hairs = np.sin(a * 5.14 - b * 3.7 + 0.83 * mid) + 0.76 * np.cos(
        a * 3.94 - b * 4.01 + 0.62 * large
    )
    c = tint(
        c,
        np.array([6.0, 6.0, 8.0]) + 2.13 * mid[:, None],
        np.clip(arc * (0.873 + 0.09 * hairs + 0.042 * fine), 0.0, 1.0),
    )
    crease = a - 0.44 * (y - 57.0) - 0.18 * large - 0.29 * np.sin(0.31 * y)
    c += (
        bell(y, 62.0, 9.51)
        * f
        * (
            13.2 * bell(crease, 8.1, 2.04)
            - 25.41 * bell(crease, 5.4, 1.39)
            - 11.31 * bell(crease, 1.41, 1.31)
        )
    )[:, None]
    side = f * bell(d, 14.7, 6.61)
    for slope in (-0.73, -0.33, 0.14):
        w = h - slope * (d - 9.8) + 0.43 * mid
        c += (side * (10.0 * bell(w, -1.11, 0.72) - 16.1 * bell(w, -0.38, 0.56)))[:, None]
    return c


def mouth(c, x, y, noise, ring):
    fine, mid, large = noise
    height = y - lips.seam(x)
    bottom = ease((-height + 1.5) / 3.0)
    # Short creases abut the compressed lip horizontally at different
    # places above and below the seam. The deeper ones wind onto skin.
    curve = x + 0.012 * x * height + 0.27 * large + 0.18 * mid
    curve += bottom * (0.59 * np.sin(0.23 * x + 1.0) + 0.73)
    stripes = np.sin(1.02 * curve + 0.14 * mid + 0.91 * np.sin(0.61 * x)) + 0.42 * np.cos(
        2.91 * curve
    )
    flake = ease((stripes - 0.48) / 0.69) * ease((mid + large + 1.47) / 1.99)
    fissure = ease((-stripes - 0.64) / 0.7)
    upper = bell(ring, 6.7, 1.87)
    lip = np.array([62.0, 43.0, 45.0]) + (fine * 4.21 + mid * 3.94 + large * 2.78)[:, None]
    lip += bottom[:, None] * [6.0, 6.0, 8.0]
    lip += (11.61 * upper * (0.5 + bottom * 0.52) + 48.0 * flake - 23.8 * fissure)[:, None]
    lip *= 1.0 - (0.31 * ease((abs(x) - 14.0) / 9.0))[:, None]
    base = tint(c, lip, ease((ring - 4.3 - 0.27 * mid) / 1.9))
    base *= 1.0 - (0.18 * fissure * bell(ring, 4.3, 1.36))[:, None]
    return tint(base, np.array([13.0, 6.0, 8.0]), ease((ring - 8.61) / 2.23))


def surface(data, maps, pores):
    x, y, z, _nx, ny, _nz, ao, ring = data.T
    noise = mottle(x, y, z)
    fine, mid, large = noise
    a = abs(x)
    f = ease((-z - 28.0) / 35.0)
    skin = np.array([88.4, 82.5, 78.8]) + (fine * 3.01 + mid * 2.7 + large * 2.32)[:, None]
    warmth = f * bell(y, 2.0, 14.73) * bell(x, 1.0, 19.6)
    warmth += bell(y, 26.0, 31.0) * bell(z, 3.0, 18.0) * ease((a - 68.0) / 9.0)
    skin += warmth[:, None] * [7.11, -1.4, -0.19]
    skin += (
        f[:, None]
        * np.array([2.0, 3.45, 7.0])
        * (bell(y, 72.0, 38.0) + 0.72 * bell(y, 6.0, 27.0))[:, None]
    )
    beard = f * bell(y, -45.0, 21.4) * ease((56.0 - a) / 26.3)
    skin -= beard[:, None] * (
        [9.41, 6.2, 5.4] + 6.17 * np.maximum(0.0, -0.72 * fine - mid - 0.59)[:, None]
    )
    # Restore old casting grain only on the exposed parts of the face.
    old = sample(pores, 374.3 - 2.91 * x, 539.4 - 2.55 * y)
    grain = bell(y, -4.0, 22.0) * bell(a, 37.0, 16.0)
    grain += (
        0.73 * bell(y, 9.0, 22.0) * bell(x, 0.0, 18.0)
        + 0.61 * bell(y, 82.0, 18.0) * bell(x, -10.0, 19.0)
        + 0.87 * bell(y, -58.0, 13.0) * bell(x, 3.0, 36.4)
    )
    skin += np.clip(old, -16.0, 21.0) * (grain * f)[:, None]
    skin = orbits(skin, x, y, f, noise)
    angled = bell(y, 45.0 - 0.31 * (a - 24.0), 18.8) * bell(a, 31.0, 22.71)
    skin *= 1.0 - (f * angled * 0.363)[:, None]
    # Paired curves of the nostrils, a cold shine on the nasal bridge
    # and a swept-back crease at the corner of the wing.
    tip = bell(y, 5.0, 7.74) * bell(x, 1.71, 9.0)
    bridge = bell(y, 22.0, 16.0) * bell(x, 1.0, 4.83)
    skin += f[:, None] * (7.47 * bridge + 9.71 * tip)[:, None] * (1.0 + 0.24 * mid[:, None])
    hole = bell(a, 11.84, 5.02) * bell(y, -5.71 + 0.36 * (a - 11.0) - 0.029 * (a - 12.0) ** 2, 2.06)
    base = bell(y, -9.4, 5.41) * bell(a, 5.45, 11.76)
    skin *= 1.0 - (f * (0.761 * hole + 0.33 * base))[:, None]
    fold = a - 21.0 + 0.51 * (y + 5.0) - 0.0063 * (y + 11.0) ** 2 + 0.25 * mid
    skin += (
        f * bell(y, -9.33, 20.6) * (8.67 * bell(fold, 4.73, 3.56) - 22.46 * bell(fold, 0.23, 1.93))
    )[:, None]
    lipside = bell(y, -28.0, 8.0) * bell(a, 23.61, 6.0)
    chin = bell(y, -47.1 + 0.002 * x * x, 3.72) * bell(a, 5.0, 16.41)
    skin -= (f * (23.7 * lipside + 22.31 * chin))[:, None]
    skin = mouth(skin, x, y, noise, ring)
    dark, ridge = trace(maps, x, y, z, ring)
    scabs = f * (
        bell(y, 86.0, 20.0) * bell(x, -13.0, 21.0)
        + bell(y, -46.0, 19.0) * bell(a, 21.0, 17.2)
        + bell(y, 4.0, 14.38) * bell(x, 44.0, 13.3)
    )
    bloom = ease((mid + 0.44 * large + 0.31 * fine - 0.31) / 1.35)
    skin += (scabs * (bloom * 14.11 + 1.97 * fine))[:, None]
    skin += (-67.3 * dark + 45.2 * ridge * (0.86 + 0.14 * mid + 0.12 * fine))[:, None]
    # The collar occludes the lower part, leaving two ridges visible
    # along the sternomastoid and an angular throat below the chin.
    neck = ease((-y - 43.0) / 53.0) * ease((z + 74.0) / 36.0)
    angle = a + 0.31 * (y + 63.0) + 0.62 * large
    cord = bell(angle, 25.0, 4.1) - 0.61 * bell(angle, 19.7, 3.85)
    throat = bell(y, -94.0, 10.79) * bell(x, -1.5, 10.1) * ease((-z + 12.0) / 34.0)
    skin += neck[:, None] * (12.6 * cord + 17.4 * throat + 4.11 * ny)[:, None]
    skin *= 1.0 - (neck * (0.19 + 0.49 * ease((-y - 79.0) / 56.0)))[:, None]
    skin *= (
        1.0
        - (0.44 * ease((y - 89.0) / 32.0) + 0.21 * bell(y, 70.0, 32.0) * ease((a - 40.0) / 33.0))[
            :, None
        ]
    )
    skin = shadow(skin, x, y, z, noise)
    return np.maximum(2.0, skin * np.maximum(0.26, 1.0 - 1.18 * ao[:, None]))


def paint(a, ao, ring):
    p = a.parts[4]
    data = np.c_[p["POSITION"].astype(float) * 1000.0, p["NORMAL"], ao, ring]
    maps = relief(dry.CRACKS, lambda k: np.array(k, float))
    src = np.asarray(Image.open(BytesIO(a.g.image_bytes(0))), float)
    pores = src - gaussian_filter(src, (3.21, 3.21, 0.0))
    rgb = raster(p, data, 1024, 1024, lambda u: surface(u, maps, pores))
    gain = np.full((1024, 1024), 0.019)
    gain[769:] = 0.023
    encode(a, 0, rgb)
    encode(a, 1, bump(rgb, gain))
    material(a, 4)["roughnessFactor"] = 0.809


def shadow(skin, x, y, z, noise):
    from .hair import edge

    fine, mid, large = noise
    a = abs(x)
    angle = np.arctan2(x, 6.0 - z)
    # The bases of the wet locks cover the broken, slightly stubbly
    # hairline. Draw the dark transition under them, not on the helix.
    line = y - edge(angle) + 0.84 * mid + 0.36 * fine
    hair = 1.0 - ease((a - 71.0) / 6.0) * bell(y, 27.0, 38.0) * ease((z + 15.0) / 17.0)
    hair *= ease((y + 35.0) / 18.0)
    under = ease((line + 19.0) / 24.0) * hair
    tips = ease((line + 31.0) / 21.0) * hair
    side = ease((a - 42.0) / 28.0) * bell(y, 51.0, 42.0) * ease((-z + 14.0) / 24.0)
    skin *= 1.0 - (0.51 * under + 0.18 * tips + 0.19 * side)[:, None]
    skin = tint(
        skin,
        np.array([16.0, 14.0, 17.0]) + 2.42 * mid[:, None],
        ease((line + 9.0 + large) / 11.0) * hair,
    )
    f = ease((-z - 43.0) / 31.0)
    # Follow the hollow outside of the nostril and the raised muzzle.
    wing = bell(y, 1.7, 9.47) * f
    groove = a + 0.147 * y - 20.2
    turn = bell(groove, 0.0, 1.82) + 0.89 * bell(a, 11.0, 2.39)
    skin += (wing * (9.63 * bell(a, 14.4, 2.78) - 16.3 * turn))[:, None]
    fold = a + (0.51 * y - 0.0081 * y * y) - 16.61 + 0.26 * large
    skin -= (f * bell(y, -11.0, 17.1) * bell(fold, 0.21, 2.58) * 12.14)[:, None]
    underlip = bell(y, -48.2, 5.12) * bell(x, 2.0, 16.0)
    shade = bell(y, -10.0, 22.0) * bell(a, 52.0, 17.24)
    side = bell(x, 36.0, 12.8) * bell(y, 22.0 - 0.29 * (x - 25.0), 8.47)
    skin *= 1.0 - (f * (0.21 * underlip + 0.219 * shade + 0.11 * side))[:, None]
    # Cold crescent of reflected light on the cheek and a thin
    # reddish edge to the lower waterline, interrupted at the lashes.
    d = a - 31.76
    h = y - face.lid(x)
    damp = bell(h, -4.23 + 0.014 * d * d, 0.92) * ease((13.0 - abs(d)) / 4.0) * f
    crest = bell(h, -17.3 - 0.24 * d, 4.17) * bell(d, 8.0, 11.81) * f
    skin += damp[:, None] * [34.0, 8.0, 11.0]
    skin += (crest * (9.41 + 7.83 * mid + 4.96 * fine))[:, None]
    return skin
