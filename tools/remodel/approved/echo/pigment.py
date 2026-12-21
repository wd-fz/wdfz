"""Warm rim on the eyelid, offset brows, flaking glaze and a split, dry lower lip."""

from io import BytesIO

import numpy as np
from hollow.craquelure import relief, trace
from hollow.glaze import material
from PIL import Image
from pupils.shape import bell, ease
from pupils.tone import mottle
from scipy.ndimage import gaussian_filter
from wraith.ink import bump, encode, raster, sample, tint

from . import fissures, grimace, shape


def eyelids(base, x, y, z, noise):
    fine, mid, large = noise
    a = abs(x)
    h = y - shape.lid(x)
    d = a - 31.4
    front = ease((-z - 37.0) / 27.0)
    mask = front * bell(h, 1.5, 18.0) * bell(d, 0.0, 22.8)
    # Bruised mauve at the lower orbital rim. Let a dry highlight
    # escape between the bag and the darker crease underneath.
    bruised = bell(h, -4.0, 12.98) * bell(d, 0.26, 17.92) * front
    base = tint(base, base * [0.65, 0.56, 0.59], bruised)
    iris = bell(d, 0.0, 10.0)
    area = front * ease((18.36 - abs(d)) / 6.6)
    top = h - 3.84 * iris - 1.61 + 0.43 * np.sign(x) + 0.05 * d
    low = h + 2.53 * iris + 1.62 - 0.12 * np.sign(x) + 0.06 * d
    line = 1.17 * bell(top, -0.31, 1.18) + 0.52 * bell(top, 2.62, 1.24)
    line += 0.59 * bell(low, 0.48, 1.63) + 0.36 * bell(low, -4.37, 1.21)
    bright = bell(low, -1.31, 0.87) * 17.32 + bell(top, 1.73, 1.01) * 8.13
    base *= 1.0 - (0.239 * mask + 0.241 * line * area)[:, None]
    rim = area * bell(low, -0.18, 0.51) * (0.81 + 0.22 * mid)
    base += (area * bright)[:, None] + rim[:, None] * [24.0, 11.1, 12.8]
    damp = bell(low, -2.57, 1.61) * mask * bell(d, -0.78, 11.0)
    base += damp[:, None] * [22.0, -0.43, -0.21]
    shadow = bell(h, -9.2, 2.13) * bell(d, 1.41, 11.16) * front
    base -= (shadow * (11.88 + 2.31 * large))[:, None]
    # Sparse hairs at the inner edge, a tapered arch over the outer corner.
    nh = y - shape.brow(x)
    span = ease((a - 9.0 - 0.56 * large) / 7.1) * ease((55.8 - a + mid * 0.64) / 17.34) * front
    width = 1.31 + 1.09 * bell(d, -7.0, 13.32)
    hairs = np.cos(3.61 * x - 1.71 * nh * np.sign(x) + mid * 0.67)
    hairs += 0.67 * np.sin(2.29 * x - 2.6 * nh * np.sign(x) + 0.19 * large)
    ink = span * bell(nh + 0.19 * fine, 0.0, width + 0.18 * hairs)
    base *= 1.0 - (span * bell(nh, 0.0, 7.9) * 0.29)[:, None]
    base = tint(
        base,
        [14.0, 12.0, 14.0] + (0.92 * large + 4.0 * hairs)[:, None],
        ink * (0.62 + 0.136 * hairs),
    )
    return base


def lips(base, x, y, z, noise, ring, seam=grimace.seam):
    fine, mid, large = noise
    h = y - seam(x)
    low = ease((1.14 - h) / 3.18)
    a = abs(x)
    lines = np.cos(3.41 * x + 0.38 * h + 0.39 * fine) + 0.61 * np.sin(
        2.2 * x - 0.11 * h * h + 0.67 * mid
    )
    pink = np.array([91.0, 62.0, 64.0]) + (5.1 * fine + 4.76 * lines + 2.24 * large)[:, None]
    stain = bell(a, 17.84, 6.14)
    chip = ease((fine + 0.71 * mid + 0.46 * large - 0.63) / 1.74) * (0.52 + 0.44 * lines)
    frost = bell(ring, 5.96, 2.45) * (stain + 0.51 * low)
    pink += (frost * chip)[:, None] * [56.0, 76.0, 84.0]
    gleam = (1.0 + 0.35 * lines + 0.23 * fine) * low * bell(ring, 6.83, 1.24)
    pink += gleam[:, None] * [12.3, 14.0, 15.6]
    pink *= ((0.733 + 0.267 * low) * (1.0 - 0.41 * ease((a - 13.0) / 10.0)))[:, None]
    border = ease((ring - 3.25 - 0.13 * mid) / 1.96)
    color = tint(base, pink, border)
    depth = ease((ring - 7.2) / 4.4)
    return tint(color, np.array([12.0, 6.0, 8.0]), depth)


def glaze(base, x, y, z, noise, ring, maps):
    fine, mid, large = noise
    mask = ease((-z - 22.0) / 31.0) * ease((7.0 - ring) / 4.0)
    valley, edge = trace(maps, x + 0.13 * mid, y - 0.12 * large, z, ring)
    patch = bell(x, 43.31 + 0.23 * y, 13.31) * bell(y, 1.0, 22.1)
    patch += 0.88 * bell(x, 2.0, 16.34) * bell(y, 64.91, 19.27)
    patch += 0.79 * bell(x, 2.0, 6.47) * bell(y, 28.81, 10.14)
    patch += 0.63 * bell(x, -32.1, 7.3) * bell(y, 8.4, 17.43)
    patch += 0.94 * bell(x, 15.0, 6.34) * bell(y, -46.0, 5.71)
    salt = ease((0.81 * large + 0.71 * mid + 0.61 * fine + 0.96) / 2.31)
    coat = patch * mask * salt
    base += (coat * (20.0 + 7.12 * fine))[:, None] * [0.973, 1.0, 1.064]
    base += (edge * 25.1 - valley * 36.0)[:, None]
    return base


def skin(data, maps, pores, seam=grimace.seam):
    x, y, z, _nx, _ny, _nz, ao, ring, shade = data.T
    noise = mottle(x, y, z)
    fine, mid, large = noise
    a = abs(x)
    front = ease((-z - 37.0) / 31.0)
    pore = sample(pores, 514.0 + x * 3.71 + 0.31 * z, 433.0 - y * 3.73 + 0.12 * x).mean(1)
    grain = 2.36 * fine + 1.29 * mid + 1.44 * large + np.clip(pore, -9.0, 9.0) * 0.48
    color = np.array([95.6, 89.1, 87.6]) + grain[:, None]
    angle = bell(a, 52.6, 12.17) * bell(y, -21.0, 21.1) * ease((-z - 18.0) / 27.0)
    color -= angle[:, None] * [11.7, 13.7, 12.3]
    color = eyelids(color, x, y, z, noise)
    # The nasal bridge is in shadow on the side turned away from
    # the exposed iris. The tip and one alar rim stay damp.
    nose = bell(a, 6.1, 9.26) * bell(y, 5.14, 7.93)
    bridge = bell(a, 0.0, 6.5) * bell(y, 27.3, 14.1)
    color += (front * (nose * 14.91 + bridge * 6.88) * (0.91 + 0.38 * fine))[:, None]
    nostril = bell(y, -5.22 + 0.22 * (a - 9.6) - 0.061 * x, 1.93) * bell(a, 10.14, 3.23)
    floor = bell(y, -7.84, 4.2) * bell(a, 2.0, 13.6)
    wing = bell(y, 2.23, 7.1) * bell(a, 17.17 - 0.23 * y, 2.23)
    pinch = bell(y, 13.21, 13.31) * bell(a, 13.46 - 0.24 * y, 4.09)
    fold = a - 20.91 + 0.468 * (y + 10.0) - 0.0054 * (y + 8.0) ** 2
    crescent = bell(y, -11.83, 17.39) * bell(fold, 0.0, 2.61)
    under = bell(a, 4.0, 16.4) * bell(y, -49.0 + 0.0031 * a * a, 4.76)
    corner = bell(a, 22.31, 6.48) * bell(y, -27.91, 8.27)
    dim = (
        nostril * 0.62
        + floor * 0.39
        + wing * 0.25
        + pinch * 0.16
        + crescent * 0.21
        + under * 0.28
        + corner * 0.28
    )
    color *= 1.0 - np.minimum(0.87, dim * front)[:, None]
    color = lips(color, x, y, z, noise, ring, seam)
    color = glaze(color, x, y, z, noise, ring, maps)
    neck = ease((-y - 39.0) / 42.0) * ease((z + 71.0) / 41.0)
    collar = ease((-y - 73.0) / 48.0)
    color *= 1.0 - (neck * (0.21 + 0.46 * collar))[:, None]
    # The paired cords arc around the larynx and disappear under
    # the jaw. A soft cast shadow connects the chin to the throat.
    tendon = a - 28.4 - 0.37 * (y + 98.0) + 0.041 * (z - 7.0)
    atlas = ease((-y - 54.0) / 31.0) * ease((y + 151.0) / 33.0) * ease((z + 72.0) / 32.0)
    light = bell(tendon, 0.0, 5.6) * 11.3 - 9.71 * bell(tendon, -6.9, 5.71)
    light += 5.7 * bell(a, 0.0, 10.2) * bell(y, -99.0, 21.0)
    light -= 23.4 * bell(y, -74.0, 16.2) * ease((19.0 - z) / 43.0)
    light -= 5.7 * bell(y - 0.177 * z - 0.012 * x * x, -106.0, 2.01)
    color += atlas[:, None] * (light + 1.94 * mid)[:, None]
    color *= np.maximum(0.22, 1.0 - 0.98 * ao[:, None])
    color *= 1.0 - 0.79 * shade[:, None]
    # Very short, dark roots descending in the same direction as the
    # individual locks. Fade across the crease at each temple.
    phase = a + 0.34 * (y - 44.0) - 0.002 * (y - 44.0) ** 2 + 0.87 * np.sin(0.21 * a + 0.075 * y)
    grain = np.sin(phase * 2.73 + 0.27 * mid) + 0.66 * np.cos(phase * 5.3 + 0.23 * large)
    hairline = 82.0 - 0.32 * a - 0.0019 * a * a + 0.041 * np.maximum(0.0, a - 28.0) ** 1.1
    h = y - hairline - 2.4 * np.sign(x) + grain * 1.62 + mid * 1.51
    roots = ease((h + 14.0) / 16.0) * ease((-z - 11.0) / 27.0)
    temple = (
        ease((a - 38.0 - 0.16 * (36.0 - y)) / 23.0)
        * ease((y + 6.0) / 29.0)
        * ease((-z + 2.0) / 37.0)
    )
    dark = np.array([9.0, 8.0, 11.0]) + (grain * 1.74 + mid)[:, None]
    color = tint(color, dark, np.maximum(roots, temple * (0.58 + 0.042 * grain)))
    return np.maximum(2.0, color)


def paint(a, ao, ring, shade):
    p = a.parts[4]
    data = np.c_[p["POSITION"].astype(float) * 1000.0, p["NORMAL"], ao, ring, shade]
    maps = relief(fissures.CRACKS, lambda k: np.array(k, float))
    src = np.asarray(Image.open(BytesIO(a.g.image_bytes(0))), float)
    pores = src - gaussian_filter(src, (3.21, 3.21, 0.0))
    rgb = raster(p, data, 1024, 1024, lambda d: skin(d, maps, pores))
    encode(a, 0, rgb)
    gain = np.full((1024, 1024), 0.016)
    gain[769:] = 0.021
    encode(a, 1, bump(rgb, gain))
    material(a, 4)["roughnessFactor"] = 0.712
