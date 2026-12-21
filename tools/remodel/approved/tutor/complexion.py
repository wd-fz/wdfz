"""X04. Coal-shadowed eyes, a wrinkled nose and a dried chalk trail."""

from io import BytesIO

import numpy as np
from hollow.craquelure import relief, trace
from hollow.glaze import material
from PIL import Image
from pupils.shape import bell, ease
from pupils.tone import mottle
from scipy.ndimage import gaussian_filter
from wraith.ink import bump, encode, raster, sample, tint

from . import skull, snarl

# Uneven, branching chips are concentrated on the left cheek and jaw.
SCARS = [
    (
        0.71,
        [
            (-56, 33),
            (-54, 28),
            (-55, 26),
            (-51, 23),
            (-52, 20),
            (-50, 14),
            (-52, 12),
            (-51, 7),
            (-48, 5),
            (-47, 1),
            (-45, -1),
            (-46, -6),
            (-42, -9),
            (-42, -12),
            (-39, -18),
            (-37, -18),
            (-36, -22),
            (-33, -24),
        ],
    ),
    (0.57, [(-52, 12), (-56, 11), (-57, 8), (-61, 6), (-62, 2), (-66, 1)]),
    (0.43, [(-42, -9), (-40, -8), (-37, -11), (-32, -10), (-30, -12)]),
    (
        0.61,
        [
            (-46, -6),
            (-49, -8),
            (-50, -11),
            (-54, -11),
            (-55, -15),
            (-59, -17),
            (-59, -21),
            (-56, -23),
        ],
    ),
    (
        0.62,
        [
            (-39, -18),
            (-43, -20),
            (-47, -18),
            (-49, -19),
            (-51, -23),
            (-56, -23),
            (-56, -25),
            (-53, -29),
            (-55, -32),
        ],
    ),
    (0.47, [(-50, -11), (-47, -14), (-47, -18)]),
    (0.47, [(-59, -21), (-62, -21), (-64, -24)]),
    (
        0.62,
        [
            (-51, -23),
            (-49, -26),
            (-50, -30),
            (-46, -32),
            (-47, -35),
            (-44, -38),
            (-39, -38),
            (-37, -36),
            (-35, -37),
        ],
    ),
    (0.45, [(-43, -20), (-42, -25), (-40, -27), (-39, -30), (-36, -32)]),
    (0.42, [(-40, -27), (-46, -28), (-46, -32)]),
    (0.36, [(-46, -28), (-49, -26)]),
    (0.44, [(-44, -38), (-45, -41), (-41, -43), (-41, -46), (-38, -51), (-35, -52)]),
    (0.48, [(-42, -12), (-45, -13), (-47, -14)]),
    (0.61, [(-54, -11), (-55, -6), (-52, -1), (-53, 3), (-51, 7)]),
    (0.39, [(-53, 3), (-58, 1), (-62, 2)]),
    (0.38, [(-62, 2), (-61, -3), (-58, -4), (-55, -6)]),
    (
        0.47,
        [
            (52, 24),
            (53, 17),
            (51, 14),
            (52, 11),
            (49, 8),
            (49, 1),
            (44, -3),
            (44, -6),
            (42, -8),
            (44, -12),
            (42, -14),
            (42, -18),
            (40, -21),
        ],
    ),
    (0.54, [(44, -12), (49, -13), (52, -11), (55, -13), (58, -17), (63, -15)]),
    (0.39, [(44, -6), (40, -5), (39, -3), (37, -4), (34, -3)]),
    (
        0.45,
        [(43, -26), (43, -30), (46, -34), (45, -37), (47, -41), (44, -45), (40, -48), (40, -52)],
    ),
    (0.41, [(12, -67), (7, -66), (4, -62), (1, -63), (0, -60), (-3, -59)]),
]


def paint(a, ao, ring):
    p = a.parts[5]
    data = np.column_stack([p["POSITION"].astype(float) * 1000.0, p["NORMAL"], ao, ring])
    maps = relief(SCARS, lambda path: np.array(path, float))
    src = np.asarray(Image.open(BytesIO(a.g.image_bytes(0))), float)
    pores = src - gaussian_filter(src, (3.27, 3.27, 0.0))
    pix = raster(p, data, 1024, 1024, lambda d: skin(d, maps, pores))
    encode(a, 0, pix)
    gain = np.full((1024, 1024), 0.016)
    gain[769:] = 0.018
    encode(a, 1, bump(pix, gain))
    material(a, 5)["roughnessFactor"] = 0.552


def eyes(base, x, y, z, fine, mid, large):
    a = abs(x)
    front = ease((-z - 35.0) / 24.0)
    d = a - 32.5
    h = y - skull.line(x)
    pad = front * bell(d, 0.3, 19.7)
    upper = h - 2.16 + 0.0128 * d * d
    lower = h + 4.92 - 0.0164 * d * d + 0.31 * np.sin(0.67 * x)
    # Short upper lashes and a watery lower lid rising to the side.
    lash = ease((14.8 - abs(d)) / 4.7)
    bruised = bell(h, -1.37, 11.43) * pad
    c = tint(base, base * [0.58, 0.46, 0.49], bruised)
    c += ((14.6 * bell(upper, 1.88, 1.43) - 27.32 * bell(upper, 3.63, 0.84)) * pad * lash)[:, None]
    c -= ((23.11 * bell(lower, -2.33, 1.14) + 17.1 * bell(lower, -6.8, 1.04)) * pad)[:, None]
    c += ((12.8 * bell(lower, -4.53, 1.86) + 9.3 * bell(lower, -8.6, 0.84)) * pad)[:, None]
    c += ((1.0 + 0.16 * mid) * pad * bell(lower, -0.61, 0.89) * lash)[:, None] * [38.0, 26.0, 26.0]
    c -= ((34.6 * bell(upper, -0.02, 1.58) + 14.3 * bell(lower, 0.26, 0.72)) * lash * pad)[:, None]
    c -= (
        bell(d, 12.0, 4.4)[:, None]
        * (
            front
            * (
                bell(h, 1.0 - 0.42 * (d - 11.0), 0.81) * 15.5
                + bell(h, 0.34 * (d - 12.0), 0.69) * 20.1
                + bell(h, -3.0 - 0.67 * (d - 10.0), 0.81) * 14.62
            )
        )[:, None]
    )
    # The brows begin just above the furrow. Short, separate hairs
    # follow the ridge, tapering at the outer end rather than curling.
    b = y - skull.brow(x) - 0.46 * large - 0.53 * mid - 0.9
    blade = front * ease((a - 6.0 + 0.43 * b) / 9.0) * ease((57.0 - a) / 16.9)
    u = b + 0.52 * np.sin(0.43 * a)
    thick = 7.76 - 0.114 * (a - 22.0)
    brush = np.sin(3.61 * a - 4.62 * b - 0.016 * (a - 28.0) ** 2 + 0.77 * mid)
    brush += np.sin(5.3 * a - 1.66 * b - 0.56 * large)
    dye = bell(u, 0.0, thick) * (0.655 + 0.123 * brush + 0.08 * fine + 0.068 * mid)
    c = tint(c, np.array([15.0, 15.0, 18.0]) + 2.8 * mid[:, None], np.clip(blade * dye, 0.0, 1.0))
    wrinkle = front * bell(y, 61.0, 10.1)
    m = a - 0.317 * (y - 60.0) - 0.19 * large - 0.14 * mid
    r = 13.7 * bell(m, 6.0, 1.69) - 20.4 * bell(m, 3.6, 1.13) - 12.3 * bell(m, 10.4, 1.1)
    return c + (wrinkle * r)[:, None]


def lips(c, x, y, z, fine, mid, ring):
    a = abs(x)
    h = y - snarl.seam(x)
    b = ease((-h + 2.0) / 5.0)
    lines = np.sin(2.7 * x - 0.22 * h + 0.32 * mid) + np.cos(5.1 * x - 0.031 * h * h - 0.45 * mid)
    lip = np.array([109.0, 82.0, 84.0]) + (lines * 4.0 + 4.3 * fine + 2.1 * mid)[:, None]
    glow = bell(ring, 6.57, 1.21) * b * (0.88 + 0.24 * lines + 0.25 * fine)
    lip += glow[:, None] * [42.0, 39.0, 43.0]
    lip *= ((0.67 + 0.33 * b) * (1.0 - 0.51 * ease((a - 14.0) / 11.0)))[:, None]
    w = ease((ring - 3.58 - 0.14 * mid) / 1.98)
    color = tint(c, lip, w)
    return tint(color, np.array([10.0, 4.0, 6.0]), ease((ring - 7.12) / 4.91))


def skin(data, maps, pores):
    x, y, z, nx, ny, nz, ao, ring = data.T
    fine, mid, large = mottle(x, y, z)
    a = abs(x)
    front = ease((-z - 25.0) / 33.0)
    mottling = fine * 2.95 + mid * 1.56 + large * 1.8
    base = np.array([114.0, 107.0, 106.0]) + mottling[:, None]
    # A warm rim on the ears and jaw, and greyer stubble under the mouth.
    warmth = bell(z, 5.0, 19.0) * ease((a - 68.0) / 8.21) * bell(y, 26.0, 29.0)
    warmth += front * bell(y, 4.0, 9.3) * bell(a, 7.0, 12.0)
    base += warmth[:, None] * [5.0, -2.0, -3.1]
    beard = front * ease((36.0 - a) / 9.0) * bell(y, -46.0, 18.4)
    stubble = np.minimum(0.0, fine - 0.41 * mid)
    base += beard[:, None] * (np.array([-11.2, -8.0, -7.0]) + stubble[:, None] * 6.11)
    base += (
        front[:, None]
        * (bell(a, 6.0, 12.39) * bell(y, -14.35, 5.17))[:, None]
        * [-16.0, -11.0, -8.0]
    )
    base = eyes(base, x, y, z, fine, mid, large)
    # A short furrow over the bridge. Three faint, broken forehead lines.
    r = y - 0.38 * np.sin(0.31 * x) - 0.46 * large - 0.81 * np.sin(0.141 * x) + 0.0029 * x * x
    for h in [75.14, 83.8, 93.6]:
        w = front * bell(x, -2.0, 34.8) * (0.86 + 0.12 * large + 0.12 * mid)
        base += (w * (9.67 * bell(r, h - 1.13, 1.14) - 17.29 * bell(r, h, 0.73)))[:, None]
    nose = bell(a, 6.31, 6.0) * bell(y, 4.0, 3.91)
    shine = front * (22.0 * nose + 16.77 * bell(a, 2.7, 5.4) * bell(y, 23.0, 16.1))
    base += (shine * (0.84 + 0.4 * fine + 0.15 * mid))[:, None]
    nostril = bell(y, -2.31 + 0.16 * (a - 9.0) + 0.43 * np.sign(x), 1.87) * bell(a, 10.41, 3.58)
    hollow = bell(y, -4.86, 3.8) * bell(a, 2.0, 12.2)
    crease = bell(a, 18.42 - 0.51 * y, 1.46) * bell(y, 1.9, 7.7)
    base *= (1.0 - front * (0.79 * nostril + 0.51 * hollow + 0.25 * crease))[:, None]
    fold = a - 22.87 + 0.443 * (y + 8.0) - 0.0067 * (y + 11.0) ** 2
    force = front * bell(y, -15.0, 19.61)
    base += (force * (11.8 * bell(fold, 4.93, 2.66) - 23.3 * bell(fold, 1.26, 1.66)))[:, None]
    base -= (front * (23.4 * bell(y, -49.6 + 0.0041 * x * x, 4.9) * bell(x, 2.0, 17.64)))[:, None]
    base = lips(base, x, y, z, fine, mid, ring)
    base = chalk(base, x, y, z, fine, mid, large, maps, ring)
    base = dermis(base, x, y, z, fine, mid, large, pores, ring)
    base = roots_shading(base, x, y, z, fine, mid, large)
    # Sternomastoid turns into the shirt. Leave the chin clear even
    # at the side where the angle of the jaw meets the neck.
    neck = ease((-y - 44.0) / 43.0) * ease((z + 67.0) / 39.0)
    shadow = ease((-y - 76.0) / 49.0)
    arc = abs(x) + 0.31 * (y + 64.0) + 2.3 * np.sin(0.08 * y) + 0.36 * large
    tendon = bell(arc, 24.0, 4.0) - 0.68 * bell(arc, 19.4, 3.8)
    fold = y - 0.21 * z + 0.0045 * x * x + 0.61 * mid
    shade = neck * (0.19 + 0.47 * shadow + 0.12 * bell(fold, -91.0, 1.46) - 0.073 * tendon)
    base *= 1.0 - shade[:, None]
    return np.maximum(2.0, base * np.maximum(0.21, 1.0 - 1.23 * ao[:, None]))


def chalk(base, x, y, z, fine, mid, large, maps, ring):
    p = ease((-z - 28.0) / 23.0)
    dark, light = trace(maps, x + 0.26 * mid, y + 0.17 * mid, z, ring)
    ash = bell(x, -48.34, 10.77) * bell(y, -10.0 - 0.82 * (x + 52.0), 24.8)
    ash += 0.62 * bell(x, -39.0, 6.91) * bell(y, -31.0, 13.31)
    ash += 0.57 * bell(x, 48.0, 8.67) * bell(y, -10.1, 17.0)
    ash += 0.7 * bell(x, 2.0, 10.36) * bell(y, -61.0, 6.72)
    root = bell(x, -20.58, 2.97) * bell(y, -32.6, 2.86)
    drip = bell(y, -50.1, 22.36) * ease((y + 73.0) / 6.0) * ease((-y - 30.3) / 5.0)
    edge = x + 22.51 + 0.093 * (y + 41.0) + 0.44 * np.sin(0.476 * y) + 0.23 * mid
    h = bell(edge, 0.0, 1.06 + 0.24 * np.sin(0.43 * y))
    smear = bell(edge, 0.0, 3.1)
    band = drip * (h * 0.9 + smear * 0.28)
    stain = bell(x, -56.6, 8.33) * bell(y, -11.0, 15.46) + bell(x, 48.8, 8.14) * bell(
        y, -24.0, 9.15
    )
    base += p[:, None] * stain[:, None] * [-6.0, -21.0, -19.0]
    salt = ash * ease((large + mid * 0.77 + 1.42) / 2.71) + root + band
    powder = salt * p * ease((mid * 0.31 + fine * 0.62 + 1.05) / 1.67) * ease((8.0 - ring) / 3.0)
    base += powder[:, None] * [37.0, 41.0, 46.0]
    base += p[:, None] * (ash * 7.4 * fine)[:, None]
    base += (light * 35.0 - dark * 42.0)[:, None]
    return base


def dermis(base, x, y, z, fine, mid, large, pores, ring):
    # Separate the high frequency part of the old skin from the old
    # spectacle frame, eyeballs and fringe. Apply it only to exposed
    # patches, avoiding the duplicated seams under the ears.
    face = ease((-z - 36.0) / 32.0) * ease((68.0 - abs(x)) / 16.0)
    a = abs(x)
    u = 376.9 - 3.11 * x
    v = 551.37 - 2.61 * y
    texture = sample(pores, u, v)
    cheek = face * ease((12.0 - y) / 12.7) * ease((y + 69.0) / 14.43) * ease((a - 24.0) / 10.0)
    chin = bell(y, -60.8, 5.61) * bell(x, -3.0, 21.0) * face
    base += np.clip(texture, -19.0, 25.0) * (0.69 * cheek + 0.51 * chin)[:, None]
    # Dusty pores catch the light on the nose and chin; the edges
    # compress under the brow and around the higher corner of the lip.
    nose = bell(a, 0.21, 14.72) * bell(y, 1.0, 8.6) * face
    grain = sample(pores, 378.7 - 2.76 * x, 560.1 - 2.37 * y)
    base += np.clip(grain, -26.0, 26.0) * (nose * 0.56)[:, None]
    upper = face * ease((y - 54.0) / 9.0) * ease((101.0 - y) / 20.0) * ease((53.0 - a) / 14.0)
    grain = sample(pores, 418.72 - 1.47 * x + 0.23 * y, 357.0 - 2.41 * (y - 62.0))
    base += np.clip(grain, -18.0, 31.0) * 0.46 * upper[:, None]
    temple = face * bell(y, 28.1, 18.61) * bell(a, 51.0, 9.47)
    midline = face * bell(y, 28.0, 29.0) * bell(a, 3.6, 5.13)
    upper_lip = bell(y, -16.8, 5.28) * face * bell(x, -11.2, 9.6) * ease((3.8 - ring) / 3.0)
    base += (upper_lip * 0.59 + temple * 0.59 + midline * 0.37)[:, None] * np.clip(
        sample(pores, 382.73 + 2.83 * x, 299.36 - 1.91 * y), -17.0, 23.0
    )
    # Soft occlusion beneath the arch, down both sides of the nose,
    # below the raised cheek and along the fold beside the nostril.
    arch = bell(y, 47.11 + 0.21 * (a - 27.0), 10.1) * bell(a, 30.0, 21.0)
    flanks = bell(y, 18.0, 22.0) * bell(a, 16.6 - 0.193 * y, 6.76)
    tract = bell(y, -6.1, 19.3) * bell(a, 28.1 - 0.4 * y, 6.0)
    corner = bell(y, -31.0, 8.4) * bell(a, 20.0, 7.5)
    side = bell(a, 54.0, 13.6) * bell(y, -19.31, 19.4)
    shade = 0.49 * arch + 0.49 * flanks + 0.32 * tract + 0.19 * corner + 0.181 * side
    base *= 1.0 - (shade * face)[:, None]
    base += (
        face[:, None]
        * bell(a, 31.0, 16.0)[:, None]
        * bell(y, 30.0, 9.4)[:, None]
        * [4.0, -6.0, -5.0]
    )
    base += (
        np.array([0.938, 0.97, 1.1])
        * (face * (9.8 * bell(y, 78.14, 17.0) * bell(a, 21.0, 31.19) + 0.69 * mid + fine * 0.61))[
            :, None
        ]
    )
    halo = face * bell(a, 2.0, 7.13) * bell(y, 6.0, 14.0) * ease((mid + 0.38) / 1.73)
    base += (halo * 14.0 * (0.77 + 0.39 * fine))[:, None]
    return base


def roots_shading(base, x, y, z, fine, mid, large):
    from .hair import hairline

    a = np.arctan2(x, 6.0 - z)
    edge = hairline(a)
    h = y - edge + 1.4 * mid
    tufts = np.sin(27.0 * a + 0.098 * y) + 0.62 * np.sin(38.0 * a - 0.06 * y + 0.23 * large)
    hairs = np.cos(347.0 * a + 0.68 * y + 1.19 * mid) + np.sin(231.0 * a - 0.28 * y + 0.37 * mid)
    roots = ease((h + 16.3 + tufts * 4.1 + 2.33 * hairs) / 19.7)
    burns = bell(abs(a), 1.14 + 0.0009 * (y - 52.0), 0.117) * ease((y - 22.0 + 4.0 * large) / 31.0)
    burns *= ease((abs(x) - 50.0) / 16.0) * ease((-z - 12.0) / 24.0)
    m = 1.0 - (1.0 - roots) * (
        1.0 - np.clip(burns * (0.78 + 0.13 * tufts + 0.13 * hairs), 0.0, 1.0)
    )
    hair = np.array([19.0, 19.0, 21.0]) + (4.61 * fine + 3.26 * hairs + 4.14 * tufts)[:, None]
    return tint(base, hair, m * ease((y + 36.0) / 19.0))
