"""Twenty-four contours roll the compressed lip into a narrow, shut seam."""

import numpy as np
from pupils.shape import bell, ease
from tutor import snarl

# Half width, upper and lower rise, depth and falloff towards the corners.
BANDS = [
    (36.9, 19.9, 20.3, -105.62, 24.08),
    (33.8, 17.4, 17.5, -105.21, 22.1),
    (30.3, 15.1, 15.3, -105.1, 19.64),
    (27.9, 12.6, 13.4, -105.72, 17.85),
    (25.9, 10.6, 11.8, -106.51, 16.69),
    (24.9, 8.92, 10.5, -107.38, 15.66),
    (24.28, 7.45, 8.93, -108.91, 15.25),
    (23.65, 5.81, 7.43, -110.01, 14.64),
    (23.02, 4.11, 5.61, -110.49, 14.33),
    (22.8, 2.65, 3.44, -110.13, 13.43),
    (22.47, 1.36, 1.78, -109.21, 12.39),
    (22.17, 0.72, 0.85, -107.79, 11.45),
    (22.11, 0.48, 0.55, -105.91, 10.81),
    (22.27, 0.52, 0.59, -104.01, 10.34),
    (22.7, 0.9, 1.03, -101.7, 9.88),
    (23.29, 1.69, 2.06, -99.46, 9.3),
    (24.46, 3.84, 4.43, -96.75, 9.0),
    (25.06, 7.0, 7.83, -93.7, 8.88),
    (25.51, 10.41, 11.89, -89.1, 7.07),
    (24.12, 12.01, 13.2, -84.5, 6.21),
    (22.46, 12.71, 13.61, -80.9, 5.1),
    (20.1, 11.74, 12.17, -76.68, 3.12),
    (15.41, 9.4, 9.58, -72.1, 2.65),
    (9.9, 5.94, 6.11, -68.9, 1.26),
]


def seam(x):
    # Lower one corner, dent the centre under the philtrum and break
    # the line near the compressed side of the mouth.
    return (
        -30.7
        - 0.032 * x
        - 0.00282 * x * x
        + 0.77 * bell(x, -13.2, 6.81)
        - 0.85 * bell(x, 1.0, 5.41)
        - 0.48 * bell(x, 18.3, 3.1)
        + 0.16 * np.sin(0.62 * x)
    )


def profile(i, theta):
    span, upper, lower, depth, sweep = BANDS[i]
    c, s = np.cos(theta), np.sin(theta)
    pull = ease(i / 5.0) * ease((20.0 - i) / 5.0)
    x = span * c + 0.77 * pull
    h = np.sign(s) * abs(s) ** 0.81
    rise = np.where(s > 0.0, upper, lower)
    bow = bell(abs(x), 6.69, 3.84) - 0.31 * bell(x, 0.0, 3.97)
    y = seam(x) + h * rise * (1.0 + 0.048 * c)
    y += np.maximum(s, 0.0) ** 2 * bow * bell(i, 6.0, 2.82) * 2.06
    y -= np.minimum(s, 0.0) ** 2 * bell(x, 3.0, 12.0) * bell(i, 6.0, 2.95) * 0.81
    z = depth + sweep * c * c
    z += np.minimum(s, 0.0) ** 2 * (1.38 + 5.21 * ease((5.5 - i) / 4.3)) * ease((21.0 - i) / 6.0)
    z += pull * (0.23 * np.sin(0.58 * x) + 0.37 * bell(x, -15.9, 4.11))
    z -= bow * np.maximum(s, 0.0) ** 2 * bell(i, 6.51, 3.1) * 0.63
    p = np.c_[x, y, z]
    if i < 4:
        p += (snarl.root(theta) - p) * [0.52, 0.32, 0.16, 0.041][i]
    return p


def finish(v, f, n, ring):
    from pupils.shape import normal, unit
    from tutor import skull

    out = skull.lids(v, f, n, ring)
    x, y, _ = v.T
    # A near-horizontal strip faces the key light just inside the lower lip.
    # Bend its shading into the face of the lip, preserving the undercut.
    w = ease((ring - 8.0) / 2.0) * ease((18.0 - ring) / 3.0) * ease((seam(x) - y + 0.02) / 0.44)
    w *= ease((out[:, 1] + 0.04) / 0.33)
    if not w.any():
        raise ValueError("X06 missing lower lip")
    sides = normal(v, f)
    for _ in range(16):
        q = out.copy()
        q[:, 2] -= w * 3.24
        q = unit(q)
        align = np.sum(sides * unit(q[f].mean(1)), axis=1)
        if align.min() > 0.145:
            return q
        w[np.unique(f[align <= 0.145])] *= 0.67
    raise ValueError("X06 lip rim")
