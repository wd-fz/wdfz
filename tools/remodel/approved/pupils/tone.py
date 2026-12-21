"""R05 local physical-space colour for temple, ears, neck, layered hair and cornea."""

import numpy as np
from finish_mesh import bell, ease
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import map_coordinates

LATTICE = np.random.default_rng(5205).standard_normal((79, 79, 79))


def mottle(x, y, z):
    q = np.array([x, y, z])

    def field(scale, shift):
        return map_coordinates(
            LATTICE, q * scale + shift, order=1, mode="grid-wrap", prefilter=False
        )

    fine = field(1.16, 11.0) + field(2.15, -22.0) * 0.58 + field(0.56, 1.7) * 0.84
    p = field(0.26, -13.7) + 0.76 * field(0.47, 33.0) + 0.51 * field(0.16, 7.5)
    blot = field(0.086, 17.0) + 0.74 * field(0.047, 44.2) + 0.44 * field(0.135, 48.3)
    return 1.53 * fine, 1.57 * p, 1.52 * blot


def fall(x, y, z):
    # Continuous polar locks. Only integer multiples of azimuth cross the rear seam.
    a = np.arctan2(x - 1.0, -68.0 - z)
    b = np.arctan2(np.hypot(x - 1.0, z + 68.0), y - 1606.0)
    q = a + 0.133 * np.sin(1.82 * b - 0.35) * np.cos(a * 2.0)
    q += 0.089 * np.sin(a * 3.0 + 0.62) * b + 0.074 * np.sin(2.73 * b + 0.31 * np.sin(a * 6.0))
    q += 0.021 * np.sin(5.0 * a - 4.92 * b) + 0.0062 * np.sin(17.0 * a + 3.7 * b)
    locks = np.sin(29.0 * q + 2.1 * np.sin(5.0 * q - 1.8 * b) + 1.9 * b) + 0.63 * np.sin(
        q * 47.0 + b * 5.14
    )
    tuft = np.sin(q * 73.0 + 0.89 * np.sin(21.0 * q) + 2.1 * b) + 0.45 * np.sin(119.0 * q + b * 5.9)
    fine = np.sin(q * 218.0 + 3.7 * np.sin(9.0 * q + 1.2 * b))
    fine += 0.91 * np.cos(317.0 * q + 1.6 * np.sin(58.0 * q + b * 2.77) - 4.61 * b)
    fine += 0.77 * np.sin(443.0 * q + 0.83 * np.sin(72.0 * q) + 7.6 * b)
    return locks, tuft, fine


def cap_shader(coord, old):
    x, y, z, ao = coord.T
    f, t, g = fall(x, y, z)
    p, mid, blot = mottle(x, y, z)
    sheen = bell(y, 1670.0, 34.0) + 0.64 * bell(y, 1653.0, 42.0) * ease((-z - 124.0) / 47.0)
    strength = 1.04 + 0.25 * sheen
    v = 2.12 * f + 2.38 * t + 1.62 * g + 0.58 * p + 0.81 * mid + 0.58 * blot
    silk = np.maximum(0.0, 0.4 + 0.42 * g + 0.38 * t + 0.37 * f) ** 2 * 2.2
    value = (v + silk) * strength + 3.0 * sheen
    target = np.array([13.0, 15.0, 18.0]) + value[:, None]
    target *= np.clip(1.0 - 0.65 * ao, 0.43, 1.0)[:, None]
    return np.clip(target * 0.82 + np.clip(old, 6, 38) * 0.18, 5.0, 57.0)


EDGE = [
    (-179, 1610),
    (-151, 1601),
    (-140, 1594),
    (-125, 1589),
    (-112, 1584),
    (-100, 1576),
    (-92, 1569),
    (-84, 1568),
    (-77, 1575),
    (-69, 1586),
    (-55, 1598),
    (-44, 1602),
    (-35, 1595),
    (-23, 1576),
    (-10, 1555),
    (0, 1541),
    (15, 1533),
    (25, 1527),
    (44, 1530),
    (68, 1537),
]
edge = PchipInterpolator(*np.array(EDGE).T)


def face_shader(coord, old):
    x, y, z, ao = coord.T
    a = abs(x - 1.05)
    s = np.sign(x)
    p, m, blot = mottle(x, y, z)
    f, t, g = fall(x, y, z)
    sep = np.clip(z, -179, 68)
    base = edge(sep) + s * 1.04 + 2.85 * f + 1.75 * t + 1.2 * g
    d = y - base
    # The stained front stays intact, including the diagonal scar.
    ink = ease((z + 132.0) / 16.0)
    cheekbone = bell(y, 1555.0, 23.0) * ease((-z - 64.0) / 40.0)
    hinge = bell(y, 1501.0, 19.0) * bell(z, -64.0, 31.0)
    tear = bell(y, 1546.0, 22.0) * ease((-z - 121.0) / 9.0) * (s < 0.0)
    bridge = ease((a - 29.0) / 23.0)
    jaw = ease((y - 1453.0) / 46.0)
    tone = 56.4 + 12.3 * jaw + 9.2 * cheekbone + 4.3 * hinge - 5.9 * ease((z + 29.0) / 43.0)
    tone += p * 1.64 + 1.44 * m + 1.39 * blot + 1.03 * blot * bell(y, 1542.0, 51.0)
    tone -= 6.3 * bell(y - 0.68 * (z + 85.0), 1527.0, 29.0) * bell(z, -84.0, 31.0) + 3.8 * bell(
        y, 1562.0, 22.0
    ) * bell(z, -81.0, 18.0)
    # sternomastoid and under-jaw shading
    tone -= 12.7 * bell(y, 1473.0 + 0.19 * (z + 80.0), 10.0) * ease((-z - 22.0) / 42.0)
    cord = bell(z, -58.0 - 0.41 * (1500.0 - y), 10.0) * ease((1548.0 - y) / 63.0)
    tone += 9.67 * cord - 7.1 * bell(z, -26.0, 13.0) * ease((1527.0 - y) / 48.0)
    flesh = np.array([3.7, -0.28, -0.90]) + tone[:, None]
    ear = (
        ease((a - 59.0) / 9.0)
        * ease((z + 76.0) / 11.0)
        * ease((-z - 10.0) / 14.0)
        * ease((y - 1544.0) / 16.0)
        * ease((1615.0 - y) / 12.0)
    )
    warmth = ear * (1.0 + 0.32 * bell(y, 1561.0, 10.0) - 0.17 * bell(y, 1597.0, 7.0))
    flesh += (
        ear[:, None]
        * (
            10.5 * bell(y, 1587.0, 29.0)
            + 7.0 * bell(y, 1558.0, 7.0)
            - 9.0 * bell(z, -54.0, 9.0) * bell(y, 1580.0, 12.0)
        )[:, None]
    )
    flesh += warmth[:, None] * [3.3, -0.15, -0.65]
    flesh *= (1.0 - 0.165 * bell(d, -3.0, 21.0) - 0.81 * np.minimum(0.82, ao))[:, None]
    # Wisps grow out from the skin and are progressively interrupted by the helix.
    hair = (
        np.array([15.0, 16.0, 19.0])
        + (1.69 * f + 1.59 * t + 1.16 * g + 0.82 * p + 0.49 * m + 1.2 * blot)[:, None]
    )
    fade = ease((d + 13.0) / 26.0) * (1.0 - ear * 0.947)
    target = flesh + (np.maximum(6.0, hair) - flesh) * fade[:, None]
    mix = ink * (1.0 - 0.92 * tear) * np.maximum(bridge, ease((z + 54.0) / 40.0))
    mix = np.maximum(
        mix, ease((z + 129.0) / 25.0) * ease((1534.0 - y) / 33.0) * ease((a - 20.0) / 17.0)
    )
    mix *= ease((y - 1414.0) / 32.0) * ease((1678.0 - y) / 47.0)
    base = old + ((0.95 * mix - 0.14 * ear)[:, None]) * (np.clip(target, 6.0, 134.0) - old)
    # Remove the projected shirt highlights from the front of the throat.
    throat = ease((1465.0 - y) / 22.0) * ease((-z - 20.0) / 32.0) * ease((61.0 - a) / 22.0)
    neck = 71.0 + 2.3 * p + 2.75 * m + 1.2 * blot + 7.3 * bell(a, 17.0 + 0.28 * (1452.0 - y), 7.0)
    neck -= 12.2 * bell(a, 0.0, 12.0) * bell(y, 1427.0, 17.0) + 13.6 * ease((1434.0 - y) / 27.0)
    neck -= 6.4 * ease((a - 21.0) / 17.0)
    return base + throat[:, None] * (np.array([6.0, 0.5, -1.0]) + neck[:, None] - base)


def sclera(q, anchors):
    x, y, z = q.T
    side = (x > 0).astype(int)
    h, k, d = np.array(anchors)[side].T
    rx = x - h
    ry = y - k
    r = np.hypot(rx, ry)
    ang = np.arctan2(ry, rx)
    d0 = np.sign(x) * rx
    ripple = np.sin(ang * 40.0 + side * 5.4 + np.sin(5 * ang) * 3.0 + 0.5 * r)
    veins = np.sin(ang * 68.0 + side + np.cos(ang * 4.0 + r * 0.23) * 1.7)
    cap = np.sin(ang * 16.0 + side - 0.66 * r + np.sin(ry * 0.96) * 0.66) ** 16
    shadow = 0.96 - 0.48 * ease((z - d - 1.0) / 7.0) - 0.16 * ease((ry + 0.7) / 5.9)
    shadow -= (
        0.29 * ease((d0 - 5.5) / 6.5)
        + 0.46 * ease((-d0 - 4.65) / 4.3)
        + 0.19 * ease((ry + 4.0) / 4.0)
    )
    base = np.tile([58.0, 60.0, 64.0], (len(q), 1))
    base += np.array([3.0, -11.0, -10.0]) * cap[:, None] * ease((r - 6.0) / 7.0)[:, None]
    iris = np.tile([23.0, 24.0, 25.0], (len(q), 1))
    iris += (2.3 * ripple + 1.6 * veins - 5.0 * bell(r, 5.65, 0.60) + 2.0 * np.cos(ry * 2.0 + ang))[
        :, None
    ]
    iris *= np.clip((1.0 - ry * 0.065)[:, None], 0.74, 1.32)
    iris += ease((2.95 - r) / 1.05)[:, None] * (np.array([13.0, 15.0, 17.0]) - iris)
    base += ease((6.42 - r - 0.06 * ripple) / 0.91)[:, None] * (iris - base)
    glint = bell(rx, -1.0 + 0.23 * side, 0.50) * bell(ry, -0.62, 0.36)
    base *= np.clip(shadow, 0.24, 1.07)[:, None]
    base += np.array([28.0, 34.0, 40.0]) * glint[:, None]
    return np.clip(base, 8.0, 149.0)


def cotton(coord, old):
    """The pale undershirt has its own V and a line of stitching below the rim."""
    x, y, z, _ = coord.T
    winding = np.arctan2(abs(x), -z - 17.0)
    f = np.clip((winding - 0.018) / 1.366, 0.0, 1.0)
    hem = 1399.0 + 39.2 * f
    scale = 20.6 + 6.0 * np.sin(np.pi * f)
    b = np.clip((y - hem) / scale, 0.0, 1.0)
    h = scale * (1.0 - b)
    p, m, blot = mottle(x, y, z)
    worn = 2.36 * p + 3.48 * m + 3.9 * blot
    stitch = bell(h, 1.86, 0.54) * (0.48 + 0.52 * np.cos(f * 178.0 + 0.23))
    value = 119.0 + 12.0 * b - 22.0 * bell(b, 0.0, 0.29) - 47.0 * ease((f - 0.11) / 0.64)
    value += worn - 11.0 * stitch + 9.0 * bell(h, 0.84, 0.74) - 12.0 * ease((0.047 - f) / 0.047)
    value -= 9.0 * bell(f, 0.22, 0.071) + 21.0 * bell(f, 0.75, 0.25)
    return np.clip((value[:, None] + np.array([1.0, 1.0, 4.0])) * 0.96 + old * 0.04, 26.0, 156.0)
