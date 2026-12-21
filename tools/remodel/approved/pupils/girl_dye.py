"""R05. Sew the back panel and sleeve stripes in the new rest pose."""

import numpy as np
from finish_mesh import bell, ease
from scipy.interpolate import PchipInterpolator

from pupils.tone import mottle


def garment(q, old, tree, count):
    x, y, z = q.T
    u = abs(x)
    p, m, d = mottle(x, y, z)
    grain = np.cos(x * 3.7 + y * 0.51 - z * 0.34) + 0.84 * np.sin(0.75 * x + 4.27 * y + 1.41 * z)
    # Indigo fold
    if count == 2016:
        v = 0.69 * (1.68 * p + 1.77 * m + 2.41 * d + 1.22 * grain) + 0.91 * np.sin(
            0.54 * x + 0.73 * z - y * 0.2
        )
        v += 2.74 * ease((-z - 38.0) / 49.0) - 6.0 * ease((77.0 - u) / 30.0) * ease(
            (z + 83.0) / 26.0
        )
        base = np.clip(np.array([24.0, 28.0, 39.0]) + v[:, None], 8.0, 82.0)
        return base + np.clip(old - base, -20.0, 26.0) * 0.18
    # School uniform in garment space
    side = ease((u - 105.0) / 53.0)
    arm = ease((u - 149.0) / 54.0)
    rib = 1.7 * np.sin(1.68 * x + 0.9 * z) + 1.06 * np.cos(1.37 * z - 0.68 * y)
    cuff = ease((924.0 - y) / 28.0)
    wave = np.sin(
        0.104 * y + 0.07 * z - 0.027 * u + 0.28 * m + 0.76 * np.cos(0.064 * z - 0.056 * y)
    )
    buckle = 4.0 * wave + 1.7 * np.cos(0.19 * y + 0.025 * z + 1.19 * np.sin(0.119 * z))
    weave = p * 1.32 + 2.25 * m + 1.03 * d + 0.63 * grain + 0.47 * rib
    salt = np.maximum(0.0, 1.16 * m + 0.72 * p + d * 0.57 - 1.78) ** 1.64
    navy = np.array([23.0, 27.0, 37.0]) + (weave * 0.71 + 1.62 * salt + 0.51 * buckle)[:, None]
    panel = 1302.0 + 17.0 * ease(u / 106.0) - 97.0 * ease((u - 117.0) / 112.0)
    panel += arm * (0.26 * z + 0.059 * (u - 222.0) + 3.1 * np.sign(x))
    panel += 1.53 * np.sin(0.049 * u + 0.021 * z) + ease((z + 45.0) / 78.0) * 6.3
    rear = ease((z - 14.0) / 52.0)
    panel += rear * (1304.0 + 0.021 * u - panel) * ease((188.0 - u) / 56.0)
    panel -= arm * 12.0 * ease((-z - 5.0) / 52.0) * ease((211.0 - u) / 37.0)
    high = y - panel
    shoulder = bell(u, 174.0, 33.0)
    rr = 113.0 + 1.11 * weave + 0.96 * buckle + 3.4 * np.sin(0.071 * x - 0.04 * y)
    rr += shoulder * (7.4 * np.sin(0.208 * x + 0.049 * z + 0.021 * y) - 9.0 * bell(u, 163.0, 3.9))
    rr += 0.118 * np.clip(old[:, 0] - 128.0, -57.0, 61.0)
    # Strain where the zipper and panel meet
    rr -= 18.0 * bell(x, 0.0, 9.4) * ease((-z - 84.0) / 27.0)
    rr -= 6.8 * bell(u, 15.0 + 0.34 * (1367.0 - y), 9.7) * ease((-z - 84.0) / 27.0)
    rr -= 10.0 * ease((y - 1405.0) / 52.0)
    cream = np.array([0.1, 0.61, 1.48]) + rr[:, None]
    light = ease((high + 1.44) / 2.88)
    smock = navy + light[:, None] * (cream - navy)
    smock *= 1.0 - 0.211 * bell(high, 0.0, 2.4)[:, None]
    smock *= 1.0 + 0.083 * bell(high, 4.65, 1.23)[:, None]
    ink = old.copy()
    sleeve = ease((u - 143.0) / 49.0)
    broad = ease((y - 1155.0) / 91.0) * ease((1474.0 - y) / 53.0)
    coverage = np.maximum(sleeve * ease((y - 904.0) / 31.0), broad)
    invert = 1.0 - ease((y - 1184.0) / 50.0)
    coverage = np.maximum(coverage, side * invert * ease((y - 943.0) / 61.0) * 0.9)
    blend = np.clip((old[:, 1] - 25.0) * 0.63, -8.0, 9.0)
    smock += (blend * invert * (1.0 - sleeve * 0.72))[:, None]
    ink += coverage[:, None] * (smock - ink)
    # The two woven sleeve tapes, including the stitch lines.
    stripe = PchipInterpolator(
        [845, 896, 937, 983, 1032, 1088, 1142, 1211, 1282, 1359, 1418, 1480],
        [-79, -75, -60, -49, -38, -36, -31, -27, -20, -17, -21, -32],
    )
    axis = stripe(y) + 2.04 * np.sin(0.029 * y + 0.67 * np.sign(x))
    arc = abs(z - axis)
    shoulder_cut = 184.0 - 73.0 * ease((y - 1320.0) / 119.0)
    reach = ease((y - 902.0) / 10.0) * ease((u - shoulder_cut) / 30.0) * ease((1446.0 - y) / 19.0)
    gap = abs(arc - 10.1)
    tape = ease((5.55 - gap) / 1.47) * reach
    seam = bell(gap, 5.8, 1.08) * reach
    clean = ease((36.0 - arc) / 11.0) * reach
    ink += clean[:, None] * (smock - ink)
    ink += tape[:, None] * ((cream * (1.0 - light)[:, None] * 0.932 + navy * light[:, None]) - ink)
    ink *= 1.0 - 0.276 * seam[:, None]
    ink *= 1.0 - (sleeve * cuff * (0.159 + 0.076 * np.cos(2.11 * z + 1.37 * x)))[:, None]
    # Cast edge shadows, using the actual turned collar points.
    near = (y > 1321.0) & (u < 165.0)
    dist = np.full(len(y), 1.0e3)
    ix = np.zeros(len(y), int)
    dist[near], ix[near] = tree.query(q[near])
    fall = ease((165.0 - u) / 27.0) * ease((y - 1321.0) / 38.0)
    shadow = 0.58 * np.exp(-dist / 23.0) + 0.17 * bell(dist, 0.0, 20.0) * ease(
        (tree.data[ix, 1] - y + 6.0) / 12.0
    )
    ink *= 1.0 - (shadow * fall)[:, None]
    return np.clip(ink, 6.0, 182.0)
