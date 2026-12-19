"""A broken part and dark wet locks dropping from the temples to the cheekbones."""

import numpy as np
from pupils.shape import bell, bvh, ease, unit
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter
from tutor import hair as crop
from wraith import locks, parting, scalp


def edge(a):
    angle = np.degrees(abs(a))
    shoulder = PchipInterpolator(
        [0, 9, 19, 31, 38, 46, 54, 60, 68, 75, 85, 96, 103, 110, 119, 129, 143, 158, 180],
        [108, 105, 99, 86, 71, 54, 39, 29, 35, 50, 64, 67, 55, 32, 11, 9, -3, 0, -6],
    )(angle)
    shoulder += 3.77 * np.sin(12.0 * a + 0.76) - 2.72 * np.cos(21.0 * a + 0.17)
    return shoulder + 11.63 * bell(a, -0.251, 0.279) - 12.58 * bell(a, 0.403, 0.29)


def cap(v, t):
    phi = np.linspace(-np.pi, np.pi, 72, endpoint=False)
    u = np.arange(1, 25) / 24.0
    a, r = np.meshgrid(phi, u)
    y = 149.31 - (149.31 - edge(a)) * r**1.92
    raw = scalp.horizontal(bvh(v, t), a, y)
    radius = gaussian_filter(raw, (0.47, 0.62), mode=("nearest", "wrap"))
    roll = ease(r / 0.42)
    loft = ease((1.0 - r) / 0.32)
    part = bell(a * roll, -0.18, 0.131) * ease(r / 0.38)
    peak = bell(a, 0.61, 0.64) * ease(r / 0.52)
    wave = (
        2.38 * np.cos(4.0 * a - 7.94 * r + 0.91)
        + 2.53 * np.cos(11.0 * a + 6.32 * r)
        + 1.11 * np.cos(17.0 * a - 5.91 * r)
    ) * roll
    h = y + loft * (12.97 + wave - 5.89 * part + 4.77 * peak)
    radius += roll * (2.04 + loft * (6.1 + 0.67 * wave - 3.56 * part + 1.31 * peak))
    back = ease((-np.cos(a) - 0.06) / 0.65) * ease((86.0 - h) / 62.0)
    radius += (
        back
        * ease((1.0 - r) / 0.22)
        * np.maximum(0.0, 105.0 - radius + np.sin(9.0 * a + 4.16 * r) * 3.3)
    )
    radius[-1] = raw[-1] + 1.88 + 1.6 * ease((abs(a[-1]) - 0.83) / 0.53)
    radius = np.maximum(radius, raw + 1.68 * ease((r - 0.53) / 0.32))
    radius += ease((0.97 - abs(a)) / 0.48) * ease((r - 0.73) / 0.26) * 2.61
    q = np.stack([radius * np.sin(a), h, 6.0 - radius * np.cos(a)], axis=-1)
    q[:, :, 0] -= 4.0 * (1.0 - roll)
    return crop.wisps(scalp.surface(q, u, [-4.0, 162.28, 6.0]), v, t, False)


# The strands crossing the nose run towards the character's left. Clear a
# patch of forehead over that eyebrow, but break up its outline at the sides.
BROW = [
    (
        2.19,
        3.0,
        (31, 133, -79),
        (34, 100, -99),
        (24, 77, -108),
        (9, 58, -119),
        (2, 42, -131),
        (-9, 34, -127),
    ),
    (2.11, 3.0, (3, 127, -89), (10, 102, -101), (13, 71, -111), (7, 51, -116), (-3, 33, -125)),
    (3.12, 4.0, (-11, 137, -80), (7, 116, -100), (9, 91, -105), (16, 65, -112), (21, 50, -111)),
    (4.12, 5.0, (-10, 148, -69), (7, 123, -98), (23, 93, -104), (25, 72, -109), (16, 56, -111)),
    (4.36, 4.0, (26, 133, -84), (37, 101, -98), (42, 73, -101), (47, 51, -95), (39, 28, -93)),
    (5.28, 5.0, (-6, 143, -73), (24, 121, -91), (36, 96, -104), (36, 73, -102), (43, 54, -96)),
    (6.53, 7.0, (-12, 142, -79), (6, 144, -91), (24, 118, -103), (28, 102, -110), (28, 68, -110)),
    (4.41, 5.0, (-12, 152, -67), (9, 136, -90), (12, 112, -106), (7, 91, -114), (5, 58, -116)),
    (4.21, 4.0, (-12, 136, -81), (0, 112, -95), (-2, 92, -108), (3, 72, -111), (5, 57, -112)),
    (2.68, 4.0, (4, 138, -79), (7, 124, -98), (11, 101, -103), (11, 83, -109), (17, 48, -113)),
    (6.32, 5.0, (-9, 154, -60), (17, 143, -82), (43, 118, -93), (44, 86, -101), (51, 57, -93)),
    (5.81, 6.0, (13, 142, -76), (34, 126, -96), (53, 105, -91), (55, 77, -90), (52, 44, -87)),
    (4.13, 6.0, (16, 131, -92), (40, 112, -93), (39, 86, -103), (36, 68, -105), (27, 57, -104)),
    (5.33, 8.0, (14, 154, -63), (43, 131, -82), (65, 98, -81), (64, 59, -78), (56, 35, -78)),
    (5.17, 5.0, (17, 145, -78), (37, 131, -91), (54, 114, -89), (54, 91, -98), (66, 49, -77)),
    (5.61, 7.0, (5, 157, -56), (39, 141, -64), (60, 118, -74), (69, 90, -75), (69, 61, -66)),
    (
        1.69,
        2.7,
        (-12, 142, -77),
        (-27, 119, -94),
        (-36, 100, -106),
        (-38, 78, -108),
        (-41, 56, -110),
    ),
    (
        1.62,
        3.0,
        (-15, 147, -72),
        (-16, 123, -91),
        (-11, 110, -101),
        (-19, 102, -105),
        (-23, 96, -110),
    ),
    (
        3.47,
        4.0,
        (-21, 137, -73),
        (-31, 102, -99),
        (-35, 79, -101),
        (-34, 64, -108),
        (-37, 51, -104),
    ),
    (4.66, 5.0, (-20, 144, -74), (-42, 119, -93), (-46, 89, -96), (-44, 63, -99), (-48, 39, -91)),
    (3.08, 5.0, (-21, 142, -76), (-37, 114, -93), (-43, 85, -97), (-47, 62, -99), (-54, 29, -87)),
    (5.76, 6.0, (-15, 147, -69), (-43, 122, -90), (-59, 98, -84), (-58, 74, -85), (-64, 52, -74)),
    (5.64, 4.0, (-9, 148, -66), (-36, 137, -84), (-53, 108, -87), (-59, 85, -92), (-56, 56, -86)),
    (
        5.41,
        7.0,
        (-13, 148, -74),
        (-32, 133, -89),
        (-33, 105, -104),
        (-41, 83, -107),
        (-39, 66, -106),
    ),
    (5.62, 8.0, (-4, 153, -56), (-35, 146, -70), (-58, 114, -86), (-68, 92, -78), (-69, 55, -67)),
    (5.14, 6.0, (-6, 149, -68), (-41, 133, -83), (-64, 111, -76), (-73, 82, -62), (-70, 34, -59)),
    (2.12, 4.0, (-26, 124, -85), (-48, 102, -91), (-62, 73, -81), (-60, 45, -82), (-53, 20, -82)),
]

TEMPLE = [
    (5.41, 6.0, (54, 118, -75), (66, 87, -71), (71, 60, -53), (61, 29, -61), (55, 15, -71)),
    (5.72, 4.0, (45, 129, -78), (68, 107, -66), (77, 74, -51), (77, 40, -34), (69, 14, -45)),
    (5.44, 7.0, (41, 139, -71), (68, 121, -66), (81, 85, -39), (78, 49, -33), (77, 21, -27)),
    (4.21, 5.0, (59, 122, -54), (78, 101, -46), (80, 69, -28), (78, 47, -16), (73, 31, -25)),
    (5.36, 6.0, (56, 121, -51), (76, 109, -44), (84, 84, -35), (86, 54, -26), (85, 40, -13)),
    (4.71, 7.0, (48, 135, -53), (76, 114, -42), (88, 76, -9), (80, 52, -10), (80, 36, -16)),
    (5.21, 6.0, (60, 112, 29), (77, 89, 35), (84, 56, 33), (81, 32, 32), (77, 12, 37)),
    (5.64, 7.0, (56, 116, 47), (72, 86, 54), (79, 66, 45), (75, 39, 36), (73, 12, 39)),
]


def guides():
    mirror = parting.mirrored
    return (
        BROW
        + TEMPLE
        + mirror(TEMPLE)
        + crop.NAPE
        + mirror(crop.NAPE)
        + parting.CROWN
        + parting.BACK
        + crop.SIDES
        + mirror(crop.SIDES)
        + parting.NAPE
        + mirror(parting.NAPE)
        + parting.SIDES
        + mirror(parting.SIDES)
        + BROW
        + parting.TUFT
        + mirror(parting.TUFT)
        + crop.ROGUE
        + mirror(crop.ROGUE)
        + parting.BACK
        + parting.CROWN
        + TEMPLE
        + mirror(TEMPLE)
    )


def wet(q, depth, spokes):
    u = np.linspace(0.0, 1.0, len(q))
    p = q.copy()
    p[1:-1] += 0.28 * (p[2:] + p[:-2] - 2.0 * p[1:-1])
    side = unit(np.cross(p - locks.C, np.gradient(p, axis=0)))
    phi = q[0] @ [0.85, -0.47, 1.37]
    crest = ease((p[:, 1] - 111.0) / 49.0)
    flutter = np.sin(phi + u * 10.46) + 0.61 * np.sin(4.51 * phi - u * 5.34)
    curve = (0.92 + 0.57 * np.sin(phi * 1.37) + 2.53 * crest) * flutter
    p += side * (curve * ease(u / 0.37))[:, None]
    # The part stays open from temple to eyebrow. Deflect the fine
    # strands on either side, then let the tips curl under the brow.
    dx = p[:, 0] + 19.75
    lock = ease((-p[:, 2] - 64.0) / 28.0) * bell(p[:, 1], 83.0, 29.0)
    p[:, 0] += 10.9 * np.tanh(dx / 5.1) * bell(dx, 0.0, 21.0) * lock
    p[:, 2] -= lock * 1.84
    # Draw stray ends aside at the two eye openings. The narrow
    # pair over the bridge has its own rail in fringe().
    dx, dy, dz = p.T.copy()
    near = bell(dy, 44.0, 15.87) * ease((-dz - 48.0) / 31.0)
    p[:, 0] += np.sign(dx) * near * bell(abs(dx), 31.75, 8.34) * 12.41
    p[:, 1] += crest * ease(u / 0.5) * (1.86 + 2.81 * np.cos(phi - u * 5.91))
    return p, depth * (0.768 if spokes == 4 else 0.89)


def dress(top, v, t, hardware):
    return locks.layers(
        top,
        hardware,
        v,
        t,
        guides(),
        61838,
        (83, 75, 106, 112),
        (1.076, 0.979, 0.91, 0.843),
        wet,
        fringe,
    )


def fringe(q, layer, i):
    # Two locks stick together down to the upper brow. Leave daylight
    # between the tips as the damp hair trails across the nose.
    # Work out the reach of this lock before its collision and normal
    # tests. Compress only the free ends, leaving every root on the cap.
    y = q[:, 1]
    if y.max() > 179.135:
        y[:] = np.minimum(y, 165.0) + 14.135 * np.maximum(0.0, y - 165.0) / (y.max() - 165.0)
    if layer or i >= 2:
        return
    rail = [
        [
            (23.9, 90.7, -103.4),
            (19.4, 79.4, -108.1),
            (13.9, 67.7, -111.9),
            (8.47, 56.4, -114.6),
            (3.44, 45.7, -116.2),
            (-3.86, 35.91, -116.9),
            (-14.3, 28.4, -115.2),
        ],
        [
            (12.0, 88.0, -103.0),
            (14.0, 76.1, -106.8),
            (13.2, 63.8, -109.6),
            (11.7, 53.6, -111.9),
            (8.43, 43.8, -113.8),
            (4.27, 34.8, -114.2),
            (-2.38, 26.6, -114.8),
        ],
    ][i]
    base = q.reshape(11, 4, 3)[-len(rail) :]
    offsets = base - base.mean(axis=1, keepdims=True)
    k = np.array([1.18, 1.31, 1.38, 1.41, 1.6, 1.91, 2.42])
    base[:] = np.asarray(rail)[:, None, :] + offsets * k[:, None, None]
