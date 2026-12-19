"""Reflected rim light on the iris and a chalk film on the teeth."""

import numpy as np
from hollow.glaze import crowns, material
from pupils.shape import bell, ease
from wraith.ink import encode, raster, tint

from . import flakes, skull, snarl, specs


def glare(data):
    x, y, z = data.T
    sign = np.sign(x)
    u = x - 31.6 * sign
    h = y - skull.line(x)
    # The frown and the crooked lenses both sit below this highlight.
    # The gaze is level, slightly off centre under the heavy upper lid.
    dx = u + 2.34 + 0.1 * sign
    dy = y - 45.71 - 0.31 * sign
    r = np.hypot(dx, dy)
    a = np.arctan2(dy, dx)
    taut = ease((abs(u) - 4.0) / 7.16)
    cords = bell(abs(u), 9.86, 3.36) * np.cos(0.73 * u + 2.7 * h + 0.75 * np.sin(1.1 * u)) ** 14
    white = (
        np.array([99.0, 97.0, 95.0]) - (taut * 29.14)[:, None] + cords[:, None] * [9.0, -7.0, -14.0]
    )
    grain = np.sin(a * 48.0 + 0.49 * r + np.sin(12.0 * a)) + np.sin(a * 71.0 + 1.41 * r) * 0.73
    iris = (
        np.array([23.0, 22.0, 23.0])
        + (grain * 5.1 + bell(r, 3.6, 1.16) * 7.2 - bell(r, 5.19, 0.43) * 8.87)[:, None]
    )
    pupil = iris * 0.13 + [4.0, 3.0, 6.0]
    color = tint(tint(white, iris, ease((5.91 - r) / 0.71)), pupil, ease((2.71 - r) / 0.48))
    color *= (1.0 - 0.478 * ease((h + 0.86) / 3.8) - 0.56 * ease((-h - 3.0) / 2.6))[:, None]
    color *= (1.0 - 0.43 * taut)[:, None]
    glint = bell(dx, 1.32, 0.42) * bell(dy, 0.62, 0.35) + 0.24 * bell(dx, 1.67, 1.13) * bell(
        dy, 0.49, 0.69
    )
    glint += bell(dx, -2.6, 1.47) * bell(dy, -2.94, 0.46) * 0.132
    return color + glint[:, None] * [113.0, 129.0, 142.0]


def paint(a):
    p = a.parts[6]
    uv = p["TEXCOORD_0"][:, 1]
    uv += 0.091 * (0.48 - np.mod(uv, 0.5)) / 0.46
    pix = raster(p, p["POSITION"].astype(float) * 1000.0, 768, 1024, glare)
    crowns(a.parts[8], pix, snarl.seam, True)
    flakes.powder(pix)
    specs.haze(pix)
    material(a, 7).update(
        baseColorTexture={"index": 2}, baseColorFactor=[1.0, 1.0, 1.0, 1.0], roughnessFactor=0.867
    )
    encode(a, 2, pix)
    material(a, 6)["roughnessFactor"] = 0.681
    material(a, 8).update(
        baseColorTexture={"index": 2}, baseColorFactor=[1.0, 1.0, 1.0, 1.0], roughnessFactor=0.911
    )
