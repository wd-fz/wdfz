"""Colour at the glass and further into the silvered mirror."""

from io import BytesIO

import numpy as np
from echo import gaze, pigment
from hollow.craquelure import relief
from hollow.glaze import crowns, material
from PIL import Image
from pupils.shape import bell, ease
from scipy.ndimage import gaussian_filter
from tutor import flakes
from wraith.ink import bump, encode, raster

from . import fractures, visage


def skin(d, maps, pores, laughing):
    x, y, z, _, _, _, ao, ring, shade = d.T
    rgb = pigment.skin(d, maps, pores, lambda x: visage.line(x, laughing) + 3.16)
    # Lips and the eye aperture have soft dark returns in the glass.
    orbit = (
        bell(y, 38.2 + 0.071 * (abs(x) - 31.0), 10.83)
        * bell(abs(x), 31.4, 18.0)
        * ease((-z - 43.0) / 14.0)
    )
    rgb *= 1.0 - 0.19 * orbit[:, None]
    a = abs(x)
    front = ease((-z - 35.0) / 34.0)
    # The bruised lower lid darkens close to the tear duct.
    bruising = front * bell(y, 30.7 + 0.056 * (a - 32.0), 9.62) * bell(a, 29.76, 18.6)
    cut = front * bell(y, -43.0, 10.4) * bell(x, 14.0, 4.43)
    cut += 0.83 * front * bell(x, -42.5 - 0.39 * (y + 15.0), 4.27) * bell(y, -13.0, 21.27)
    red = front * bell(y, -26.0, 18.0) * bell(x, -39.0, 14.28)
    rgb *= 1.0 - (bruising * 0.21 + cut * 0.24)[:, None]
    rgb += (red + cut)[:, None] * [6.79, -3.1, -2.0]
    lip = ease((ring - 3.7) / 3.0) * ease((11.0 - ring) / 4.0)
    rgb *= 1.0 - 0.19 * lip[:, None]
    slide = front * bell(a, 14.0, 9.34) * bell(y, 2.0, 7.04)
    rgb += slide[:, None] * [3.7, 2.51, 3.15]
    # A little warmth survives along the alae and in the split lip.
    width = bell(a, 12.84, 7.1)
    alar = front * width * bell(y, -1.3, 5.0)
    rgb += alar[:, None] * [11.3, 7.14, 7.31]
    h = y + 28.71
    mouth = front * ease((27.0 - a) / 11.0)
    split = bell(h, 0.43, 1.81) * mouth
    ruby = bell(h, 0.17, 6.71) * mouth * ease((11.0 - ring) / 3.1)
    if not laughing:
        pad = bell(h, -4.17, 1.2) * mouth * bell(a, 0.14, 10.01)
        rgb += ruby[:, None] * [5.4, -4.8, -3.1] + pad[:, None] * [8.8, 7.1, 9.67]
        rgb *= 1.0 - 0.43 * split[:, None]
    # Inner brow and a dull reflection off the wet lower eye rim.
    h = y - 37.4 - 0.07 * (a - 31.4)
    bag = front * bell(a, 30.77, 11.23)
    glint = bell(h, -5.2, 1.0) * bag
    rgb += glint[:, None] * [10.7, 9.3, 12.4]
    rgb *= 1.0 - 0.39 * (front * bell(a, 27.0, 16.81) * bell(h, 14.0, 3.94))[:, None]
    if laughing:
        rgb *= np.array([0.83, 0.86, 0.87])
    else:
        rgb *= np.array([0.997, 1.02, 1.06])
    return np.maximum(1.0, rgb)


def paint(a, d, laughing):
    p = a.parts[4]
    m = np.c_[p["POSITION"].astype(float) * 1000.0, p["NORMAL"], d["ao"], d["ring"], d["shade"]]
    maps = relief(fractures.LINES, lambda k: np.array(k, float))
    src = np.asarray(Image.open(BytesIO(a.g.image_bytes(0))), float)
    pores = src - gaussian_filter(src, (3.21, 3.21, 0.0))
    pix = raster(p, m, 1024, 1024, lambda val: skin(val, maps, pores, laughing))
    encode(a, 0, pix)
    gain = np.full((1024, 1024), 0.014)
    gain[769:] = 0.009
    encode(a, 1, bump(pix, gain))
    material(a, 4).update(roughnessFactor=0.809, metallicFactor=0.17)
    eye = a.parts[5]

    def look(q):
        x, y, _ = q.T
        side = np.sign(x)
        cx = 31.14 * side + (-0.44 if laughing else 0.27)
        cy = 37.21 - 0.24 * side
        dx = x - cx
        dy = y - cy
        # Darken the sclera under the upper lid and thicken the outer
        # limbus. The pupil stays on the glass even when the head tilts.
        v = q.copy()
        v[:, 0] = 31.48 * side + dx * 0.808 - 0.43 * side
        v[:, 1] = 37.42 + dy * 0.89 + 0.36 * side
        rgb = gaze.cornea(v, 0.0, 37.42) * np.array([0.823, 0.874, 0.892])
        outer = ease((np.hypot(dx, dy) - 3.0) / 6.0)
        rgb *= 1.0 - (0.297 * outer + 0.08 * ease((dy + 3.0) / 4.0))[:, None]
        speck = bell(dx, 1.69, 0.67) * bell(dy, 1.41, 0.557)
        return rgb + speck[:, None] * [73.0, 76.0, 79.0]

    pix = raster(eye, eye["POSITION"].astype(float) * 1000.0, 768, 1024, look)
    if laughing:
        crowns(a.parts[7], pix, lambda x: visage.line(x, True), True)
        y, x = np.mgrid[:1024, :768]
        mask = (x <= 144) | (x >= 624)
        pix[mask] *= np.array([0.88, 0.894, 0.91])
    flakes.powder(pix)
    encode(a, 2, pix)
    material(a, 5).update(roughnessFactor=0.848, metallicFactor=0.42)
    for i in range(6, 7 + int(laughing)):
        material(a, i).update(
            baseColorTexture={"index": 2},
            baseColorFactor=[1.0, 1.0, 1.0, 1.0],
            roughnessFactor=0.887,
        )
