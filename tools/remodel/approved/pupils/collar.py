"""R05 boy: taper the bust inside the V and turn down the stand collar."""

import numpy as np

from .pattern import pattern, undershirt
from .shape import bell, ease, gentle, improve


def neck(v, t):
    x, y, z = v.T
    q = v.copy()
    phi = np.arctan2(x, -z - 17.0)
    r = np.hypot(x, z + 17.0)
    gate = ease((1491.0 - y) / 41.0) * ease((113.0 - r) / 27.0) * ease((2.16 - abs(phi)) / 0.55)
    limit = 57.0 + 2.6 * ease((1447.0 - y) / 42.0) - 3.2 * ease((abs(phi) - 0.86) / 0.62)
    new = r - 2.46 * gate * np.logaddexp(0, (r - limit) / 2.46)
    q[:, 0] = new * np.sin(phi)
    q[:, 2] = -17.0 - new * np.cos(phi)
    gentle(t, q, gate * 0.42, 4, 0.46, 0.18)
    return improve(v, t, q, 0.38)


def collar(v, t):
    u = undershirt(v, t)
    q = v.copy()
    f = np.linspace(0, 1, 20)[None, :]
    b = np.linspace(0, 1, 5)[:, None]
    for j, sign in enumerate((-1.0, 1.0)):
        phi = 0.004 + 1.366 * f + 0.028 * b
        low = 1399.0 + 39.2 * f
        y = low + (20.6 + 6.0 * np.sin(np.pi * f)) * b
        r = 68.25 - 1.75 * b - 4.2 * f + 1.46 * np.sin(np.pi * b)
        q[u[j]] = np.stack([r * sign * np.sin(phi), y, -17.0 - r * np.cos(phi)], axis=-1)
    return q


def lapel(v, t):
    grid = pattern(v, t)
    q = v.copy()
    model = v[grid]
    opp = model[:, :, ::-1] * [-1.0, 1.0, 1.0] + [0.47, 0.0, 0.0]
    x, y, z = model.transpose(3, 0, 1, 2)
    w = (
        ease((x - 32.0) / 21.0)
        * ease((y - 1439.0) / 24.0)
        * ease((z + 92.0) / 38.0)
        * ease((29.0 - z) / 28.0)
    )
    q[grid] = model + w[..., None] * (opp - model)
    # Bring the turned-down front forward. Maintain the stand, texture grid
    # and zipped endpoints. Anchor the corner of the fold over the shoulder.
    from scipy.interpolate import PchipInterpolator as curve

    j = np.minimum(np.arange(72), 71 - np.arange(72))[None, None, :]
    s = ease((np.arange(14)[None, :, None] - 6.0) / 7.0)
    x, y, z = q[grid].transpose(3, 0, 1, 2)
    side = np.where(x < 0, -1.0, 1.0)
    dx = curve([0, 3, 8, 11, 13, 15, 19, 24, 35], [0, 6, 12, 23, 27, 14, 1, 0, 0])(j)
    rise = curve([0, 2, 5, 8, 10, 12, 13, 15, 17, 22, 35], [0, 4, 13, 23, 25, 20, 16, 3, 0, 0, 0])(
        j
    )
    depth = curve([0, 3, 8, 11, 13, 15, 19, 24, 35], [0, 2, 8, 18, 26, 17, 4, 0, 0])(j)
    placket = bell(j, 0.0, 5.0) * np.sin(np.pi * s)
    q[grid, 0] += side * (0.61 * s**1.4 * dx + 4.3 * placket)
    q[grid, 1] += 0.633 * s**1.45 * rise
    shoulder = bell(np.arange(72)[None, None, :], 54.0, 3.41) * s**1.86
    q[grid, 1] += 7.93 * shoulder
    q[grid, 2] -= 3.52 * shoulder
    q[grid, 2] += 5.4 * bell(j, 7.6, 4.1) * s**1.8 * ease(j / 3.1)
    q[grid, 2] -= -0.41 * s**1.2 * depth + 2.94 * placket
    return improve(v, t, q, 0.39)
