"""Clouded right eye. The far iris still follows the player over the ledge."""

import numpy as np
from hollow.glaze import material
from pupils.shape import bell, ease
from tutor import flakes
from wraith.ink import encode, raster, tint

from .face import lid


def gaze(data):
    x, y, _z = data.T
    right = x > 0.0
    side = np.sign(x)
    dx = x - 31.75 * side
    h = y - lid(x)
    u = dx - 0.72 + 0.26 * side
    v = y - 46.51 - 0.167 * side
    r = np.hypot(u, v)
    a = np.arctan2(v, u)
    arc = ease((abs(dx) - 4.5) / 8.0)
    lines = np.sin(a * 31.0 + 0.58 * r + np.sin(a * 11.0 + 0.94))
    lines += np.sin(a * 53.0 - r * 0.77) * 0.68 + 0.46 * np.cos(a * 19.0 + r * 1.26)
    veins = arc * np.cos(h * 2.72 + 0.48 * dx + 0.78 * np.sin(h + 1.42 * dx)) ** 22
    film = 104.6 - 31.2 * arc
    white = film[:, None] * [1.02, 0.95, 0.94] + veins[:, None] * [16.0, -5.0, -9.0]
    white += right[:, None] * [7.3, 15.8, 20.4]
    iris = np.where(right[:, None], [87.0, 105.0, 112.0], [15.0, 16.0, 14.0])
    iris += (
        (1.0 - ease((r - 4.45) / 1.69)) * lines * 4.1
        - 19.0 * bell(r, 5.21, 0.61)
        + 6.42 * bell(r, 3.13, 0.76)
    )[:, None]
    dark = np.where(right[:, None], [26.0, 34.0, 38.0], [3.0, 2.0, 2.0])
    iris = tint(iris, dark, ease((np.where(right, 1.74, 3.61) - r) / 0.53))
    # Diffuse the pupil under the cloudy film, leaving a few fine
    # darker filaments in its centre and a blue-green outer rim.
    smoke = (
        right
        * bell(r, 2.81, 3.67)
        * (0.17 + 0.097 * np.cos(1.77 * u + 0.52 * v + np.cos(1.83 * v)))
    )
    iris = tint(iris, np.array([127.0, 151.0, 156.0]), smoke)
    wet = tint(white, iris, ease((5.89 - r) / 0.69))
    lash = bell(h, 3.02 - 0.015 * dx * dx, 1.83) + 0.75 * bell(h, -4.32 + 0.019 * dx * dx, 1.06)
    wet *= 1.0 - (0.46 * lash)[:, None]
    wet *= (
        (1.0 - 0.63 * ease((h - 0.32) / 5.0) - 0.46 * ease((-h - 0.71) / 4.27)) * (1.0 - 0.54 * arc)
    )[:, None]
    sparkle = bell(u, -1.23, 0.53) * bell(v, -0.53, 0.51)
    sparkle += 0.35 * bell(u, -1.26, 1.11) * bell(v, -0.3, 0.73)
    sparkle += 0.11 * bell(u, -2.47, 0.75) * bell(v, -3.38, 0.45)
    return wet + sparkle[:, None] * [86.0, 91.0, 112.0]


def paint(a):
    p = a.parts[5]
    pix = raster(p, p["POSITION"].astype(float) * 1000.0, 768, 1024, gaze)
    flakes.powder(pix)
    encode(a, 2, pix)
    material(a, 5).update(roughnessFactor=0.939, metallicFactor=0.258)
    for slot in (6, 7):
        material(a, slot).update(
            baseColorTexture={"index": 2},
            baseColorFactor=[0.641, 0.574, 0.529, 1.0] if slot == 6 else [0.517, 0.421, 0.373, 1.0],
            roughnessFactor=0.913,
        )
