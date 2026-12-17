"""Join an asymmetrically clenched mouth to the cheeks. Dimensions in mm."""

import numpy as np
from faculty.topology import loops
from meshutil import adjacency
from pupils.shape import avg, bell, ease, gentle
from scipy.sparse.csgraph import connected_components
from wraith.oral import weave

STEPS = 60


def seam(x):
    # The left canine is more visible. The opposite lip pinches shut
    # as the corners of the mouth turn down.
    return (
        -30.12
        - 0.076 * x
        - 0.00491 * x * x
        + 1.63 * bell(x, -12.9, 8.1)
        - 1.51 * bell(x, 17.0, 6.57)
    )


def cut(v, t):
    x, y, z = v.T
    mask = (z < -63.0) & ((x / 36.7) ** 2 + ((y + 30.0 + 0.045 * x) / 20.0) ** 2 < 1.0)
    f = t[~mask[t].any(1)]
    _, g = connected_components(adjacency(f, len(v)))
    sel = g == np.bincount(g).argmax()
    u = v[sel]
    q = (np.cumsum(sel) - 1)[f[sel[f[:, 0]]]]
    rim = next(b for b in loops(q) if u[b, 2].mean() < -41.0)
    return u, q, rim


def root(theta):
    c, s = np.cos(theta), np.sin(theta)
    return np.c_[
        39.13 * c,
        -30.41 - 1.73 * c + 21.92 * s,
        -107.1 + 26.2 * c * c + 8.43 * np.minimum(0.0, s) ** 2,
    ]


def ease_boundary(v, t, rim):
    x, y, z = v[rim].T
    theta = np.unwrap(np.arctan2((y + 30.0 + 0.045 * x) / 21.0, x / 38.0))
    flat = np.linspace(-np.pi, np.pi, len(x), endpoint=False)
    warp = theta - flat
    for _ in range(6):
        warp = 0.35 * warp + 0.325 * (np.roll(warp, 1) + np.roll(warp, -1))
    theta = flat + warp
    drift = (root(theta) - v[rim]) * 0.612
    a = avg(t, len(v))
    delta = np.zeros_like(v)
    for _ in range(11):
        delta = 0.79 * (a @ delta)
        delta[rim] = drift
    v += delta
    return theta


# Half span, upper and lower rise, projection and lateral falloff.
SECTIONS = [
    (36.7, 19.9, 20.37, -106.47, 22.6),
    (33.9, 17.5, 18.2, -106.02, 20.4),
    (30.7, 15.5, 15.5, -106.48, 18.6),
    (28.7, 13.2, 13.3, -107.96, 16.94),
    (27.4, 11.3, 11.9, -109.46, 16.41),
    (26.8, 9.42, 10.44, -110.63, 16.24),
    (26.14, 7.72, 9.32, -110.73, 15.73),
    (25.58, 6.51, 8.14, -110.26, 15.12),
    (25.21, 5.72, 7.05, -109.22, 14.73),
    (24.8, 5.07, 6.18, -107.92, 14.31),
    (24.25, 4.62, 5.56, -106.68, 13.7),
    (24.08, 4.45, 5.43, -105.25, 13.02),
    (24.19, 4.57, 5.82, -103.55, 12.03),
    (24.49, 5.49, 6.67, -102.07, 11.42),
    (25.32, 7.82, 8.73, -100.46, 10.66),
    (26.75, 11.62, 12.07, -97.35, 10.1),
    (27.32, 13.71, 14.76, -92.81, 8.62),
    (27.02, 14.93, 15.32, -87.46, 8.02),
    (25.93, 14.38, 14.96, -82.72, 7.73),
    (24.42, 13.09, 13.54, -77.9, 5.62),
    (21.86, 11.28, 11.64, -74.06, 4.36),
    (17.81, 9.13, 9.17, -70.9, 3.71),
    (12.72, 6.38, 6.59, -68.34, 2.37),
    (6.6, 3.37, 3.55, -66.42, 0.87),
]


def curve(i, theta):
    s, c = np.sin(theta), np.cos(theta)
    span, upper, lower, depth, sweep = SECTIONS[i]
    curl = ease((i + 0.3) / 4.0) * ease((21.0 - i) / 6.0)
    x = span * c - 1.04 * curl
    ridge = 1.24 * bell(abs(x), 4.7, 3.69) - 0.23 * bell(x, 0.0, 1.94)
    lower_pad = 1.06 * bell(x, -3.7, 9.0)
    mid = seam(x)
    h = np.sign(s) * abs(s) ** 0.816
    asym = 1.0 - curl * (0.31 * bell(x, 16.0, 8.0) - 0.21 * bell(x, -12.37, 6.24))
    asym *= 1.0 - 0.315 * bell(i, 11.4, 4.77)
    y = mid + h * asym * np.where(s > 0.0, upper, lower)
    y += curl * (ridge * np.maximum(s, 0.0) ** 2 - lower_pad * np.minimum(s, 0.0) ** 2)
    z = depth + sweep * c * c + 0.27 * np.sin(0.381 * x) * curl
    z += np.minimum(s, 0.0) ** 2 * (1.56 + 5.03 * ease((4.4 - i) / 4.0)) * ease((21.0 - i) / 5.0)
    z += curl * (1.45 * bell(x, -12.0, 7.15) + 1.84 * bell(x, 20.3, 6.2))
    z += curl * (1.76 * bell(x, 0.0, 15.0) + 0.99 * bell(x, -5.2, 9.31))
    x *= 1.0 - 0.081 * ease((i + 0.5) / 5.0) * ease((18.0 - i) / 6.0)
    y -= 0.86 * np.maximum(s, 0.0) ** 2 * bell(i, 8.0, 4.3)
    q = np.c_[x, y, z]
    if i < 4:
        q += (root(theta) - q) * [0.37, 0.25, 0.12, 0.04][i]
    return q


def carve(points, faces, profile=curve):
    v, t, loop = cut(points, faces)
    phase = ease_boundary(v, t, loop)
    theta = phase[0] + np.linspace(0.0, 2.0 * np.pi, STEPS, endpoint=False)
    parts = [v]
    tris = [t]
    start = len(v)
    for i in range(len(SECTIONS)):
        ring = start + np.arange(STEPS)
        if i == 0:
            tris.append(weave(loop, ring, phase, theta))
        else:
            tris.extend(
                [
                    np.c_[np.roll(loop, -1), loop, ring],
                    np.c_[ring, np.roll(ring, -1), np.roll(loop, -1)],
                ]
            )
        parts.append(profile(i, theta))
        loop = ring
        start += STEPS
    tris.append(np.c_[np.roll(loop, -1), loop, np.full(STEPS, start)])
    parts.append(np.array([[0.0, -30.05, -65.7]]))
    q, f = np.vstack(parts), np.vstack(tris)
    mask = np.zeros(len(q))
    mask[tris[1]] = 1.0
    mask[len(v) : len(v) + STEPS * 3] = np.repeat([1.0, 0.74, 0.39], STEPS)
    gentle(f, q, mask, 3, 0.71, 0.04)
    return q, f, len(v)
