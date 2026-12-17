"""Two glazed eyes looking past the same shoulder and two close-set rows of enamel."""

import numpy as np
from hollow.glaze import crowns, material
from pupils.shape import bell, ease
from tutor import flakes
from wraith.ink import encode, raster, tint

from . import grimace, shape


def cornea(d, glance=8.94, elevation=39.27):
    x, y, _z = d.T
    side = np.sign(x)
    u = x - 31.48 * side
    h = y - shape.lid(x)
    # The near pupil sits just under the outer lash. Both pupils
    # slide the same way across the cornea, with a little convergence.
    dx = (u - glance + side * 0.43) * 1.19
    dy = y - elevation - 0.36 * side
    radius = np.hypot(dx, dy)
    theta = np.arctan2(dy, dx)
    threads = np.sin(theta * 55.0 + 0.41 * radius + np.sin(theta * 21.0))
    threads += 0.65 * np.cos(theta * 68.0 - 0.72 * radius)
    opening = ease((abs(u) - 4.0) / 11.0)
    vessel = np.cos(3.15 * h + 0.64 * u + 1.15 * np.sin(0.81 * u)) ** 16 * opening
    white = np.array([77.0, 73.0, 76.0]) + vessel[:, None] * [11.0, -11.0, -16.0]
    white += bell(h, -1.2, 1.5)[:, None] * [7.0, 7.0, 9.0]
    cloud = bell(radius, 3.61, 1.74)
    iris = (
        np.array([15.0, 13.0, 15.0])
        + (threads * 2.71 + 8.1 * cloud - 6.8 * bell(radius, 5.1, 0.57))[:, None]
    )
    color = tint(white, iris, ease((5.36 - radius) / 0.69))
    color = tint(color, iris * 0.12 + [4.1, 3.6, 5.3], ease((2.63 - radius) / 0.66))
    # The upper lid and the narrow lower meniscus occlude each globe.
    color *= (1.0 - 0.67 * ease((h + 0.11) / 4.15) - 0.46 * ease((-h - 0.81) / 4.26))[:, None]
    color *= (1.0 - 0.58 * opening)[:, None]
    gleam = bell(dx, 1.36, 0.41) * bell(dy, 1.48, 0.39)
    gleam += 0.33 * bell(dx, 1.13, 1.43) * bell(dy, 1.27, 0.91)
    gleam += 0.17 * bell(dx, -3.61, 1.38) * bell(dy, -3.0, 0.43)
    return color + gleam[:, None] * [87.0, 85.0, 112.0]


def paint(a):
    p = a.parts[5]
    pix = raster(p, p["POSITION"].astype(float) * 1000.0, 768, 1024, cornea)
    crowns(a.parts[7], pix, grimace.seam, True)
    # Cool the crowns by the lifted corner. The edge behind the lip
    # is in shadow while the two centre incisors pick up dull light.
    y, x = np.mgrid[:1024, :768]
    mask = (x <= 144) | (x >= 624)
    lit = bell(abs(y - 512.0), 112.0, 179.0)
    pix[mask] *= (1.02 + 0.32 * lit[mask, None]) * np.array([1.0, 1.034, 1.054])
    flakes.powder(pix)
    encode(a, 2, pix)
    material(a, 5)["roughnessFactor"] = 0.903
    for i, r in [(6, 0.897), (7, 0.923)]:
        material(a, i).update(
            baseColorTexture={"index": 2}, baseColorFactor=[1.0, 1.0, 1.0, 1.0], roughnessFactor=r
        )
