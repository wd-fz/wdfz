"""Four separate gauze panels wound from the nose to the hinge of the jaw."""

import numpy as np
from pupils.shape import bell, bvh, ease
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter, map_coordinates


def envelope(v, t):
    from mathutils import Vector

    skin = bvh(v, t)
    rows = []
    for angle in np.arange(-180, 180):
        p = np.deg2rad(angle)
        direction = Vector((-np.sin(p), 0.0, np.cos(p)))
        start = Vector((0.0, 0.0, 6.0)) - direction * 184.0
        rr = []
        for y in range(-100, 51):
            start.y = y
            hit = skin.ray_cast(start, direction, 175.0)[-1]
            rr.append(184.0 - hit if hit is not None else 44.0)
        rows.append(rr)
    return np.asarray(rows)


def taut(rad):
    from scipy.ndimage import maximum_filter

    # A tensioned diagonal cannot follow the hollow under the nose or
    # the mouth opening. Smooth across them while retaining jaw width.
    angle, height = np.mgrid[-180:180, -100:51]
    a = abs(angle)
    rim = maximum_filter(rad, (3, 3), mode=("wrap", "nearest"))
    # Below the jaw sweep gently back towards the upper neck.
    hold = 105.0 - 9.25 * ease((10.0 - height) / 31.0) - 4.08 * ease((-41.0 - height) / 31.0)
    hold -= 0.021 * a * a + 1.67 * np.maximum(0.0, -height - 74.0)
    span = np.maximum(rim, hold)
    beta = span.copy()
    for _ in range(29):
        smooth = gaussian_filter(beta, (3.35, 2.05), mode=("wrap", "nearest"))
        beta = np.maximum(span, smooth - 0.16)
    return gaussian_filter(beta, (1.71, 1.52), mode=("wrap", "nearest"))


# Angles are anatomical. Positive X is screen left in the frontal camera.
LOC = [
    -180,
    -128,
    -98,
    -74,
    -54,
    -39,
    -25,
    -15,
    -10,
    -6,
    -2,
    2,
    6,
    10,
    15,
    25,
    39,
    54,
    74,
    98,
    128,
    180,
]
PROFILE = [
    (
        [16, 8, 1, 12, 19, 22, 23, 24, 25, 25, 25, 25, 24, 23, 22, 21, 19, 16, 10, 1, 9, 16],
        [-6, -12, -18, -13, -3, 1, 3, 5, 4, 3, 2, -1, -3, -6, -8, -12, -13, -14, -16, -17, -15, -6],
    ),
    (
        [3, -1, -4, 1, 8, 13, 16, 13, 11, 10, 8, 6, 3, 1, -8, -11, -8, -9, -5, -11, -7, 3],
        [
            -19,
            -26,
            -23,
            -21,
            -14,
            -12,
            -17,
            -19,
            -20,
            -22,
            -25,
            -28,
            -30,
            -33,
            -34,
            -33,
            -25,
            -35,
            -28,
            -30,
            -28,
            -19,
        ],
    ),
    (
        [
            -15,
            -23,
            -20,
            -18,
            -18,
            -11,
            -13,
            -39,
            -46,
            -49,
            -42,
            -25,
            -23,
            -26,
            -31,
            -39,
            -40,
            -32,
            -15,
            -16,
            -19,
            -15,
        ],
        [
            -39,
            -46,
            -41,
            -41,
            -43,
            -41,
            -48,
            -54,
            -59,
            -61,
            -61,
            -59,
            -56,
            -54,
            -52,
            -51,
            -48,
            -45,
            -43,
            -47,
            -44,
            -39,
        ],
    ),
    (
        [
            -25,
            -31,
            -29,
            -25,
            -24,
            -30,
            -38,
            -45,
            -47,
            -49,
            -49,
            -50,
            -51,
            -52,
            -52,
            -50,
            -45,
            -39,
            -36,
            -32,
            -29,
            -25,
        ],
        [
            -50,
            -55,
            -56,
            -53,
            -50,
            -58,
            -68,
            -76,
            -78,
            -80,
            -82,
            -83,
            -82,
            -79,
            -74,
            -70,
            -64,
            -58,
            -57,
            -56,
            -50,
            -50,
        ],
    ),
]


def path(values, angle):
    return PchipInterpolator(LOC, values)(angle)


def radius(R, h, phi):
    return map_coordinates(
        R, np.array([np.degrees(phi) + 180.0, h + 100.0]), order=1, mode="grid-wrap"
    )


def coords(r, h, p):
    return np.stack((r * np.sin(p), h, 6.0 - r * np.cos(p)), axis=-1)


def grid(rows, n):
    i = np.arange(rows * (n + 1)).reshape(rows, n + 1)[:-1, :-1].ravel()
    return np.stack(
        [np.c_[i, i + n + 1, i + 1], np.c_[i + 1, i + n + 1, i + n + 2]], axis=1
    ).reshape(-1, 3)


def panel(R, index):
    low = [-0.49, -0.19, 0.06, 0.26, 0.35, 0.16, 0.11, 0.24, 0.54, 0.21, 0.13, 0.02, -0.18, -0.53]
    row = np.array(
        [0.0014, 0.0, 0.009, 0.043, 0.12, 0.23, 0.39, 0.54, 0.73, 0.85, 0.947, 0.989, 1.0, 0.997]
    )
    # More angular samples on the front allow separate hem rolls.
    tau = np.linspace(-np.pi, np.pi, 129)
    angles = tau - 0.48 * np.sin(tau)
    phi = np.broadcast_to(angles, (len(row), len(angles)))
    theta = np.degrees(phi)
    high, base = PROFILE[index]
    top = path(high, theta)
    bottom = path(base, theta)
    t = row[:, None]
    w = top - bottom
    raw = bottom + t * w
    h = (
        raw
        + 0.57 * np.cos(13 * phi + index * 1.7 + 0.9 * t)
        + 0.29 * np.sin(28 * phi - index + 0.72 * t)
    )
    h += 0.28 * np.sin(41 * phi + index) * bell(t, 0.012, 0.072)
    h += 0.24 * np.sin(44 * phi + index) * bell(t, 0.98, 0.072)
    # Tattered, asymmetric selvedges at the vent and below the jaw.
    a = np.sin(46.0 * phi + 2.3 * index) + 0.72 * np.sin(72.0 * phi - 1.6 * index)
    h += a * bell(t, 0.0, 0.20) * [0.46, 0.76, 0.41, 0.51][index]
    h += a * bell(t, 1.0, 0.18) * [0.39, 0.56, 0.86, 0.39][index]
    if index == 2:
        h += (
            1.42 * bell(theta, -3.5, 1.0)
            - 2.31 * bell(theta, -10.0, 1.6)
            + 2.47 * bell(theta, 4.0, 1.3)
        ) * bell(t, 1.0, 0.36)
    base = radius(R, h, phi)
    r = base + 1.50 + [1.96, 0.0, 4.13, 2.06][index] + np.array(low)[:, None]
    r += 0.45 * np.sin(phi * 10.0 - 1.78 * t + index * 1.6) + 0.26 * np.sin(24 * phi + 2.4 * t)
    q = coords(r, h, phi)
    q[:, -1] = q[:, 0]
    return q, grid(len(row), 128)


def shred(R, j):
    # A draw of unravelled cloth across the vent, a second one
    # cupping the lower lip. Both ends return to the third panel.
    n = [46, 32][j]
    knots = np.linspace(0.0, 1.0, n + 1)
    s = np.broadcast_to(knots, (5, len(knots)))
    a = [-37.0, -41.0][j] + [87.0, 82.0][j] * s
    phi = np.deg2rad(a)
    if j == 0:
        mid = (
            -27.1
            - 0.375 * a
            + 0.00064 * a * a
            - 2.5 * bell(a, -37.0, 6.0)
            + 4.3 * bell(a, -3.0, 17.0)
            + 2.4 * bell(a, 50.0, 7.0)
        )
        mid -= (2.3 + 0.034 * a) * ease((32.0 - abs(a)) / 17.0)
        span = 5.4 + 0.94 * np.sin(12.0 * phi) + 1.0 * np.sin(34.0 * phi + 1.8)
    else:
        mid = -53.0 + 0.0062 * a * a - 0.057 * a
        span = 3.7 + 0.86 * np.sin(9.0 * phi) + 0.47 * np.cos(23.0 * phi)
    d = np.minimum(s, 1.0 - s)
    w = ease(d / 0.24)
    u = np.array([-0.5, -0.4, -0.09, 0.38, 0.5])[:, None]
    h = (
        mid
        + span * u * (0.61 + 0.39 * w)
        + 0.49 * np.sin(28.0 * phi + 1.89 * j)
        + 0.45 * np.cos(42.0 * phi + 0.8 * u)
    )
    r = radius(R, h, phi) + 6.75 + w * (1.22 + 0.68 * np.sin(7.0 * phi + j * 2.0))
    r += 0.43 * bell(a, -39.0, 5.0) + 0.29 * np.cos(4.3 * u + 26.0 * phi)
    q = coords(r, h, phi)
    mesh, faces = panel(R, 2)
    triangles = mesh.reshape(-1, 3)[faces]
    for i in (0, -1):
        # Clamp both tips to the parent sheet with a thread's clearance.
        axis = np.array([np.sin(phi[0, i]), 0.0, -np.cos(phi[0, i])])
        offsets = triangles[:, 0] - q[:, i, None, :]
        d1 = triangles[:, 1] - triangles[:, 0]
        d2 = triangles[:, 2] - triangles[:, 0]
        z = np.cross(d1, d2) @ axis
        depth = np.einsum("ijk,jk->ij", offsets, np.cross(d1, d2)) / z
        u = -np.einsum("ijk,jk->ij", offsets, np.cross(d2, axis)) / z
        b = -np.einsum("ijk,jk->ij", offsets, np.cross(axis, d1)) / z
        depth = np.where((u >= 0.0) & (b >= 0.0) & (u + b <= 1.0), depth, -np.inf)
        if not (np.abs(depth.max(1)) < 5.0).all():
            raise ValueError(("loose strap", j, i, depth.max(1)))
        q[:, i] += (np.max(depth, axis=1) + (0.21 if j == 0 and i == -1 else 0.093))[:, None] * axis
    return q, grid(5, n)
