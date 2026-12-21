"""A receding hairline and a high, disordered part above the right lens."""

import numpy as np
from pupils.shape import bell, bvh, ease, unit
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter
from wraith import locks, parting, scalp


def hairline(theta):
    angle = np.degrees(abs(theta))
    turns = [
        0.0,
        11.0,
        19.0,
        27.0,
        31.0,
        37.0,
        44.0,
        51.0,
        58.0,
        62.0,
        68.0,
        73.0,
        82.0,
        90.0,
        96.0,
        104.0,
        111.0,
        117.0,
        128.0,
        139.0,
        157.0,
        169.0,
        180.0,
    ]
    heights = [
        119.0,
        121.0,
        116.0,
        113.0,
        106.0,
        97.0,
        84.0,
        68.0,
        56.0,
        59.0,
        62.0,
        67.0,
        70.0,
        68.0,
        67.0,
        58.0,
        38.0,
        23.0,
        19.0,
        11.0,
        5.0,
        3.0,
        -1.0,
    ]
    edge = PchipInterpolator(turns, heights)(angle)
    edge += 4.17 * np.sin(13.0 * theta - 0.51) + 2.11 * np.sin(28.0 * theta + 1.1)
    # The receding part is left of centre. The other side drops
    # towards the outer brow beneath the long trailing lock.
    edge += 4.82 * bell(theta, -0.29, 0.29) - 18.14 * bell(theta, 0.47, 0.33)
    return edge


def cap(v, t):
    phi = np.linspace(-np.pi, np.pi, 72, endpoint=False)
    u = np.arange(1, 25) / 24.0
    a, r = np.meshgrid(phi, u)
    y = 149.31 - (149.31 - hairline(a)) * r**1.87
    raw = scalp.horizontal(bvh(v, t), a, y)
    radius = gaussian_filter(raw, (0.51, 0.69), mode=("nearest", "wrap"))
    shoulder = ease(r / 0.46)
    volume = ease((1.0 - r) / 0.28)
    part = bell(a * shoulder, -0.224, 0.141) * ease(r / 0.33)
    crest = bell(a, 0.68, 0.56) * ease(r / 0.49)
    roll = np.sin(4.0 * a + 3.54 * r - 0.91) * 3.62 + np.cos(12.0 * a - 5.3 * r) * 1.77
    h = y + volume * (14.83 + shoulder * roll - 6.83 * part + 3.71 * crest)
    radius += shoulder * (2.73 + volume * (7.14 + roll * 0.53 - 4.16 * part + 1.91 * crest))
    back = ease((-np.cos(a) - 0.14) / 0.63) * ease((81.0 - h) / 55.0)
    radius += (
        back
        * ease((1.0 - r) / 0.17)
        * np.maximum(0.0, 103.0 - radius + np.cos(11.0 * a - 3.6 * r) * 3.4)
    )
    radius[-1] = raw[-1] + 1.6 + 1.03 * ease((abs(a[-1]) - 0.87) / 0.38)
    radius = np.maximum(radius, raw + 1.55 * ease((r - 0.64) / 0.29))
    radius += ease((0.68 - abs(a)) / 0.39) * ease((r - 0.79) / 0.19) * 2.37
    q = np.stack([radius * np.sin(a), h, 6.0 - radius * np.cos(a)], axis=-1)
    q[:, :, 0] -= 4.7 * (1.0 - shoulder)
    return wisps(scalp.surface(q, u, [-4.7, 164.14, 6.0]), v, t)


SWEEP = [
    (
        3.16,
        4.0,
        (-24, 150, -65),
        (-9, 129, -86),
        (2, 106, -108),
        (6, 87, -103),
        (13, 75, -106),
        (24, 71, -107),
    ),
    (3.61, 4.0, (-20, 132, -80), (-5, 113, -96), (2, 89, -107), (7, 72, -111), (20, 64, -110)),
    (5.47, 6.0, (-11, 148, -71), (11, 133, -91), (25, 111, -102), (24, 86, -103), (31, 66, -101)),
    (4.62, 5.0, (-17, 137, -79), (19, 120, -93), (29, 94, -104), (39, 73, -100), (39, 55, -99)),
    (6.23, 4.0, (-16, 145, -71), (7, 136, -88), (31, 118, -95), (36, 96, -98), (42, 62, -100)),
    (4.19, 4.0, (-12, 146, -73), (6, 126, -105), (16, 107, -111), (11, 80, -107), (17, 67, -109)),
    (2.83, 4.0, (-17, 150, -74), (-7, 123, -98), (-7, 103, -101), (-2, 91, -106), (18, 81, -111)),
    (3.94, 6.0, (-26, 155, -64), (-10, 135, -95), (21, 116, -103), (29, 93, -107), (24, 65, -111)),
    (4.17, 6.0, (-26, 148, -74), (-1, 144, -82), (27, 128, -98), (39, 99, -103), (47, 79, -102)),
    (6.24, 6.0, (-15, 159, -48), (5, 152, -76), (42, 128, -89), (53, 100, -91), (57, 69, -88)),
    (4.62, 4.0, (10, 146, -74), (39, 128, -92), (51, 104, -93), (58, 82, -86), (53, 59, -85)),
    (5.48, 5.0, (12, 151, -63), (44, 123, -85), (60, 106, -84), (64, 78, -79), (68, 48, -65)),
    (5.43, 8.0, (9, 158, -51), (40, 146, -59), (62, 125, -77), (70, 99, -70), (67, 69, -72)),
    (4.11, 5.0, (-17, 142, -83), (-35, 115, -98), (-43, 101, -97), (-44, 84, -91), (-50, 73, -92)),
    (4.31, 5.0, (-14, 150, -73), (-39, 133, -86), (-50, 111, -93), (-58, 89, -88), (-55, 67, -83)),
    (3.89, 4.0, (-16, 146, -75), (-39, 124, -90), (-48, 98, -96), (-53, 81, -85), (-60, 59, -75)),
    (4.64, 4.0, (-18, 139, -77), (-50, 131, -85), (-56, 112, -89), (-62, 86, -82), (-63, 66, -77)),
    (5.11, 7.0, (-16, 154, -62), (-48, 140, -76), (-66, 114, -78), (-61, 90, -82), (-69, 68, -71)),
    (4.1, 5.0, (-25, 155, -66), (-45, 144, -77), (-63, 123, -70), (-71, 91, -64), (-68, 61, -68)),
    (
        4.41,
        4.0,
        (-18, 136, -84),
        (-19, 126, -97),
        (-11, 112, -102),
        (-3, 109, -105),
        (7, 104, -108),
    ),
    (
        4.72,
        6.0,
        (-21, 143, -71),
        (-32, 144, -83),
        (-43, 125, -97),
        (-30, 107, -104),
        (-37, 91, -103),
    ),
]
SIDES = [
    (5.57, 4.0, (43, 127, -83), (66, 112, -66), (75, 91, -61), (77, 65, -50), (72, 43, -57)),
    (5.96, 7.0, (48, 141, -57), (69, 117, -60), (82, 99, -46), (83, 71, -43), (80, 49, -39)),
    (4.63, 5.0, (49, 137, -68), (68, 122, -63), (78, 99, -48), (87, 79, -32), (82, 63, -22)),
    (6.2, 7.0, (57, 132, -54), (78, 112, -46), (85, 93, -36), (81, 79, -45), (77, 58, -42)),
    (4.76, 4.0, (45, 144, -61), (78, 133, -32), (87, 99, -18), (91, 83, -21), (82, 60, -20)),
    (4.51, 6.0, (46, 132, -72), (65, 110, -71), (64, 86, -81), (75, 65, -61), (76, 44, -51)),
    (6.16, 5.0, (61, 126, -48), (81, 108, -35), (89, 82, -26), (83, 78, -11), (86, 55, -5)),
    (5.41, 8.0, (47, 142, -65), (63, 140, -51), (81, 124, -44), (98, 101, -42), (83, 87, -37)),
    (5.2, 6.0, (58, 130, 6), (74, 111, 16), (84, 83, 22), (86, 59, 23), (76, 37, 32)),
    (4.73, 8.0, (58, 123, 33), (73, 104, 41), (87, 85, 35), (82, 54, 34), (76, 28, 37)),
]


def guides():
    return (
        SWEEP
        + ROGUE
        + NAPE
        + parting.mirrored(NAPE)
        + SIDES
        + parting.mirrored(SIDES)
        + parting.TUFT
        + parting.mirrored(parting.TUFT[4:])
        + parting.CROWN
        + parting.BACK
        + parting.NAPE
        + parting.mirrored(parting.NAPE)
        + parting.SIDES
        + parting.mirrored(parting.SIDES)
        + parting.SWEEP
        + parting.TEMPLE
        + parting.mirrored(parting.TEMPLE)
        + parting.mirrored(ROGUE)
        + parting.mirrored(SWEEP)
        + ROGUE
        + parting.BACK
        + parting.CROWN
    )


def curl(q, depth, spokes):
    # Clump the flyaway roots. Add a second looser bend at the top and
    # sides, and a finer flick to the ends above the right eyebrow.
    q = q.copy()
    u = np.linspace(0.0, 1.0, len(q))
    q[1:-1] += 0.19 * (q[2:] + q[:-2] - 2.0 * q[1:-1])
    direction = unit(np.cross(q - locks.C, np.gradient(q, axis=0)))
    phase = q[0] @ [1.08, 0.47, -0.87]
    amt = (np.sin(11.0 * u + phase) + 0.63 * np.sin(5.91 * u - 1.68 * phase)) * ease(u / 0.32)
    amp = 1.61 + 0.98 * np.sin(2.61 * phase) + 2.61 * ease((q[:, 1] - 118.0) / 39.0)
    q += direction * (amt * amp)[:, None]
    front = ease((-q[:, 2] - 54.0) / 38.0) * ease((123.0 - q[:, 1]) / 44.0)
    # Pull the curl on the forehead into a smoother arc. Draw the
    # coarse band in at the nape before the thinner tips turn out.
    for _ in range(2):
        q[1:-1] += 0.291 * front[1:-1, None] * (q[2:] + q[:-2] - 2.0 * q[1:-1])
    q[:, 1] -= front * ease(u / 0.67) * 4.9
    back = ease((q[:, 2] - 5.0) / 64.0) * ease((63.0 - q[:, 1]) / 46.0)
    q[:, 1] -= back * ease(u / 0.81) * (10.4 + 5.51 * np.sin(phase))
    q[:, 2] -= back * ease(u / 0.77) * 2.93
    # Lift selected ends above the parting and turn them outwards.
    lift = ease((q[:, 1] - 111.0) / 51.0) * ease(u / 0.63)
    fan = unit(np.cross(direction, q - locks.C))
    q += lift[:, None] * fan * np.sin(phase + u * 3.72)[:, None] * 4.16
    q[:, 1] += lift * (4.38 + 3.9 * np.cos(phase - u * 4.4))
    return q, depth * 0.66


def dress(top, v, t, hardware):
    return locks.layers(
        top, hardware, v, t, guides(), 64902, (71, 82, 119, 101), (0.799, 1.017, 1.09, 1.17), curl
    )


NAPE = [
    (5.77, 4.0, (2, 58, 115), (4, 27, 110), (-4, 7, 104), (0, -4, 94), (6, -9, 87)),
    (5.24, 4.0, (7, 48, 112), (7, 33, 116), (15, 10, 106), (12, -8, 94), (13, -18, 91)),
    (5.73, 4.0, (15, 61, 112), (26, 41, 115), (24, 21, 104), (22, 0, 101), (18, -12, 95)),
    (4.83, 5.0, (18, 49, 108), (25, 31, 105), (33, 17, 99), (28, -6, 93), (32, -16, 88)),
    (5.52, 6.0, (26, 52, 103), (36, 34, 104), (39, 12, 101), (44, 5, 92), (48, -12, 83)),
    (5.11, 5.0, (39, 69, 94), (49, 48, 103), (51, 21, 94), (57, 5, 86), (53, -14, 74)),
    (4.61, 5.0, (53, 68, 81), (63, 41, 82), (61, 17, 81), (66, 4, 74), (60, -9, 72)),
    (5.36, 4.0, (59, 61, 70), (75, 46, 67), (72, 21, 65), (65, 7, 68), (66, -11, 62)),
    (4.17, 5.0, (61, 65, 52), (77, 54, 49), (79, 36, 54), (78, 12, 46), (73, -2, 41)),
]


def wisps(top, v, t, avoid_glasses=True):
    q, f, uv = top
    rng = np.random.default_rng(4715)
    i = 23 * 73 + np.arange(72)
    u = rng.uniform(0.18, 0.87, 72)
    base = q[i] + (q[i + 1] - q[i]) * u[:, None]
    x, y, z = base.T
    phi = np.arctan2(x, 6.0 - z)
    tangent = np.c_[np.cos(phi), np.zeros(72), np.sin(phi)]
    outward = np.c_[np.sin(phi), np.zeros(72), -np.cos(phi)]
    end = base + tangent * rng.uniform(-4.0, 4.0, (72, 1))
    back = ease((z - 1.0) / 64.0)
    end[:, 1] -= rng.uniform(5.0, 14.0, 72) * (1.0 + 0.39 * back)
    end += outward * (rng.uniform(0.1, 3.7, (72, 1)) + 1.84 * (1.0 - back[:, None]))
    from . import specs

    blocks = [bvh(v, t)]
    if avoid_glasses:
        blocks.append(bvh(*specs.join(specs.groups()[0])))
    for j in range(len(i)):
        v0 = q[i[j] : i[j] + 2]
        target = end[j].copy()
        for step in range(25):
            end[j] = base[j] + (target - base[j]) * (0.911**step) + outward[j] * (step * 0.59)
            hit = bvh(np.vstack([v0, end[j]]), np.array([[0, 1, 2]]))
            if not any(m.overlap(hit) for m in blocks):
                break
        else:
            raise ValueError(f"hair tip at {j} touches skin")
    uv[:, 1] *= 0.958
    uv0 = uv[i] + (uv[i + 1] - uv[i]) * u[:, None]
    uv0[:, 1] = 1.0
    indices = np.arange(len(q), len(q) + 72)
    edge = np.c_[i, i + 1, indices]
    return np.vstack([q, end]), np.vstack([f, edge]), np.vstack([uv, uv0])


ROGUE = [
    (4.26, 11.0, (-34, 136, -69), (-12, 156, -65), (21, 172, -37), (31, 181, -24), (45, 181, -39)),
    (4.11, 9.0, (25, 153, -56), (5, 157, -65), (-22, 178, -48), (-36, 175, -39), (-51, 168, -35)),
    (3.47, 13.0, (-13, 159, -57), (5, 177, -41), (-8, 181, -24), (-31, 183, -7), (-47, 171, 23)),
    (
        5.26,
        9.0,
        (-51, 135, -42),
        (-44, 158, -51),
        (-47, 166, -28),
        (-53, 173, -22),
        (-71, 161, -21),
    ),
    (4.71, 10.0, (7, 146, -78), (-12, 157, -62), (-41, 164, -66), (-59, 157, -48), (-80, 144, -33)),
    (4.52, 11.0, (-11, 157, -41), (3, 168, -46), (17, 179, -41), (25, 182, -59), (41, 167, -78)),
    (3.76, 9.0, (-38, 145, -62), (-19, 163, -51), (-4, 178, -36), (17, 180, -12), (37, 180, -1)),
    (3.47, 9.0, (-17, 152, -53), (-32, 169, -28), (-35, 179, 13), (-59, 164, 17), (-77, 158, 22)),
    (5.73, 7.0, (3, 160, 16), (26, 175, -1), (55, 167, -30), (66, 154, -32), (69, 138, -27)),
    (4.0, 8.0, (-24, 154, 15), (-50, 168, 28), (-67, 160, 15), (-84, 141, 5), (-92, 133, -11)),
    (4.79, 9.0, (41, 136, -56), (23, 162, -52), (11, 168, -60), (-2, 173, -65), (-26, 169, -60)),
]
