"""A single continuous jaw from the cheek, over the lips and back into the throat."""

import numpy as np
from faculty.topology import loops
from meshutil import adjacency
from pupils.shape import avg, bell, ease, gentle
from scipy.sparse.csgraph import connected_components
from wraith.oral import weave


def remove(v, t):
    x, y, z = v.T
    vent = (z < -65.0) & ((x / 44.0) ** 2 + ((y + 30.0 + 0.25 * x) / 17.0) ** 2 < 1.0)
    f = t[~vent[t].any(1)]
    _, g = connected_components(adjacency(f, len(v)))
    sel = g == np.bincount(g).argmax()
    return v[sel], (sel.cumsum() - 1)[f[sel[f[:, 0]]]], sel


def center(x):
    # Leave the cheek beside the left canine raised.
    return (
        -32.7
        - 0.245 * x
        + 0.00383 * x * x
        + 1.89 * bell(x, -26.0, 10.0)
        - 0.73 * bell(x, 19.0, 9.0)
    )


def muzzle(x):
    return 0.01585 * x * x + 0.38 * np.sin(0.293 * x)


def angle(v, t, loop):
    p = v[loop]
    phase = np.unwrap(np.arctan2((p[:, 1] + 30.0 + 0.25 * p[:, 0]) / 18.0, p[:, 0] / 46.0))
    base = np.linspace(-np.pi, np.pi, len(p), endpoint=False)
    bias = phase - base
    for _ in range(7):
        bias = 0.5 * bias + 0.25 * (np.roll(bias, -1) + np.roll(bias, 1))
    a = base + bias
    s, c = np.sin(a), np.cos(a)
    ideal = np.c_[
        47.1 * c,
        -30.0 - 0.24 * 47.1 * c + 18.84 * s,
        -106.9 + 35.6 * c * c + 6.7 * np.minimum(s, 0.0) ** 2,
    ]
    diff = (ideal - p) * 0.67
    A = avg(t, len(v))
    drift = np.zeros_like(v)
    for _ in range(8):
        drift = 0.83 * (A @ drift)
        drift[loop] = diff
    v += drift
    return a


# Half-width, top lip height, bottom lip height, middle depth and cheek sweep
# in mm. The two lips turn inwards independently behind the red margin.
PROFILE = [
    (45.0, 17.7, 18.1, -107.36, 33.2),
    (43.0, 15.7, 16.9, -107.88, 30.7),
    (41.0, 14.2, 15.1, -108.41, 28.7),
    (39.1, 12.33, 13.65, -108.94, 26.83),
    (37.6, 11.0, 12.3, -109.53, 25.63),
    (36.7, 9.7, 11.1, -109.6, 25.12),
    (36.1, 8.8, 10.0, -109.18, 24.68),
    (35.64, 7.91, 8.94, -108.44, 24.54),
    (35.25, 7.48, 8.32, -107.45, 24.48),
    (34.9, 7.2, 7.87, -106.15, 24.06),
    (34.71, 7.1, 7.8, -104.9, 23.75),
    (34.82, 7.28, 8.1, -103.22, 23.01),
    (35.34, 8.17, 9.2, -101.18, 22.48),
    (35.99, 10.74, 11.2, -98.34, 21.4),
    (36.32, 13.58, 14.5, -94.27, 20.53),
    (36.44, 15.5, 16.67, -89.32, 18.45),
    (35.18, 16.6, 17.1, -83.64, 15.54),
    (32.78, 16.72, 16.86, -78.95, 12.05),
    (29.32, 15.09, 15.4, -74.66, 9.12),
    (25.7, 12.85, 13.16, -70.68, 6.34),
    (20.1, 10.77, 11.2, -67.74, 4.27),
    (14.7, 8.25, 8.7, -65.61, 2.54),
    (10.1, 5.91, 5.8, -64.02, 1.42),
    (5.25, 3.1, 3.41, -63.18, 0.36),
]
SEGMENTS = 60


def carve(points, faces):
    v, t, sel = remove(points, faces)
    prev = next(loop for loop in loops(t) if len(loop) == 49)
    first = angle(v, t, prev)
    theta = np.arange(SEGMENTS) * 2.0 * np.pi / SEGMENTS + first[0]
    c = np.cos(theta)
    s = np.sin(theta)
    plane = np.sign(s) * np.abs(s) ** 0.83
    root = np.c_[
        47.1 * c,
        -30.0 - 0.24 * 47.1 * c + 18.84 * s,
        -106.9 + 35.6 * c * c + 6.7 * np.minimum(s, 0.0) ** 2,
    ]
    V = [v]
    T = [t]
    offset = len(v)
    for i, (radius, upper, lower, depth, sweep) in enumerate(PROFILE):
        mo = ease((i + 1.0) / 4.0) * ease((23.0 - i) / 7.0)
        x = radius * c - 0.87 * mo
        mid = center(x)
        y = mid + np.where(s > 0.0, upper, lower) * plane
        y += mo * (1.07 * bell(x, -21.0, 12.0) - 0.95 * bell(x, 16.0, 7.0)) * s
        y += (
            mo
            * (1.02 * bell(abs(x), 5.0, 4.0) - 0.44 * bell(x, 0.31, 3.3))
            * np.maximum(s, 0.0) ** 2
        )
        z = depth + sweep * c * c + mo * (0.47 * np.sin(0.282 * x) + 1.74 * bell(x, -25.0, 5.3))
        z += (
            np.minimum(s, 0.0) ** 2 * (1.42 + 3.47 * ease((4.0 - i) / 4.0)) * ease((21.0 - i) / 8.0)
        )
        q = np.c_[x, y, z]
        if i < 4:
            q += (root - q) * [0.63, 0.39, 0.17, 0.055][i]
        ring = offset + np.arange(SEGMENTS)
        if i == 0:
            T.append(weave(prev, ring, first, theta))
        else:
            T.extend(
                (
                    np.c_[np.roll(prev, -1), prev, ring],
                    np.c_[ring, np.roll(ring, -1), np.roll(prev, -1)],
                )
            )
        prev = ring
        V.append(q)
        offset += SEGMENTS
    T.append(np.c_[np.roll(prev, -1), prev, np.full(SEGMENTS, offset)])
    V.append(np.array([[0.0, -32.7, -62.96]]))
    # The sparse cheek boundary has 49 points, the first lip loop 60.
    # Average across the join without smoothing away the vermilion ridge.
    q = np.vstack(V)
    f = np.vstack(T)
    seam = np.zeros(len(q))
    seam[T[1]] = 1.0
    seam[len(v) : len(v) + 3 * SEGMENTS] = np.repeat([1.0, 0.8, 0.37], SEGMENTS)
    gentle(f, q, seam, 3, 0.71, 0.034)
    return q, f, sel
