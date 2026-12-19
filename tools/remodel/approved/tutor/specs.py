"""Bifocal wire frames on X04. Dimensions in head-local millimetres."""

import numpy as np
from pupils.shape import unit
from wraith.locks import tube

STEPS = 48


def wire(path, radius, loop=False, up=(0.0, 0.0, 1.0), thickness=1.0, sides=5):
    p = np.array(path, float)
    d = np.roll(p, -1, axis=0) - np.roll(p, 1, axis=0)
    if not loop:
        d[0] = p[1] - p[0]
        d[-1] = p[-1] - p[-2]
    d = unit(d)
    b = unit(np.cross(d, up))
    a = unit(np.cross(b, d))
    phi = np.arange(sides) * np.pi * 2.0 / sides
    section = (
        a[:, None, :] * np.cos(phi)[:, None] * thickness + b[:, None, :] * np.sin(phi)[:, None]
    )
    q = p[:, None, :] + section * np.broadcast_to(radius, len(p))[:, None, None]
    f = tube(len(p) + int(loop), sides)[:, ::-1]
    if loop:
        f = f % (len(p) * sides)
    else:
        i = np.arange(1, sides - 1)
        hat = np.c_[np.zeros_like(i), i, i + 1]
        f = np.vstack((f, hat[:, ::-1], hat + (len(p) - 1) * sides))
    return q.reshape(-1, 3), f


def frame(x, y):
    # Keystoned bottom edge and a slight wrap over the cheek.
    h = y - 0.048 * x
    return np.stack(
        [x + 0.104 * np.sign(x) * (y - 22.0), h, -123.91 + 0.00421 * x * x - 0.083 * (h - 22.0)],
        axis=-1,
    )


def outline(side):
    theta = np.linspace(0.0, 2.0 * np.pi, STEPS, endpoint=False)
    c, s = np.cos(theta), np.sin(theta)
    x = np.sign(c) * abs(c) ** 0.756
    y = np.sign(s) * abs(s) ** 0.76
    return np.c_[side * (31.12 + 27.32 * x), 21.29 + 13.18 * y]


def lens(side, uv):
    mid = uv.mean(0)
    # Offset each perimeter vertex inwards by the same distance,
    # including at the asymmetric inner corners.
    d = np.roll(uv, -1, axis=0) - np.roll(uv, 1, axis=0)
    p = uv + unit(np.c_[-d[:, 1], d[:, 0]]) * 0.843 * side
    pts = np.vstack([p, mid])
    v = frame(*pts.T)
    v[-1, 2] -= 1.37
    i = np.arange(STEPS)
    t = np.c_[i, (i + 1) % STEPS, np.full_like(i, STEPS)]
    if side > 0:
        t = t[:, ::-1]
    coord = (pts - mid) * [5.46, -2.36] + [384.0, 54.0 + (514.0 if side > 0.0 else 0.0)]
    return v, t, coord / [768.0, 1024.0]


def arm(side):
    line = np.array(
        [
            [59.31 + 0.073 * side, 23.41, -109.02, 0.84],
            [61.41, 23.71, -108.68, 1.16],
            [63.47, 23.84, -107.96, 1.41],
            [64.06, 24.11, -106.73, 1.35],
            [64.13, 24.73, -104.9, 0.89],
            [64.48, 25.24, -103.3, 0.93],
            [65.16, 25.79, -100.1, 1.19],
            [67.42, 29.46, -87.4, 0.72],
            [72.93, 34.85, -70.6, 0.68],
            [77.37, 42.75, -49.91, 0.73],
            [78.17, 49.36, -31.48, 0.94],
            [77.81, 51.7, -13.85, 1.15],
            [78.05, 54.655 + 0.465 * side, -2.36, 1.27],
            [78.1, 57.52 + 0.4 * side, 6.14, 1.36],
            [76.08, 55.41, 13.21, 1.28],
            [73.28, 47.03, 23.18, 0.91],
        ]
    )
    line[:, 1] -= 2.86 * side * np.clip((7.18 - line[:, 2]) / 117.0, 0.0, 1.0)
    line[:, 0] *= side
    return wire(line[:, :3], line[:, 3], up=(1.0, 0.0, 0.0), thickness=0.88)


def nosepiece(side):
    line = np.array(
        [
            [4.736 + 0.022 * side, 21.78, -123.35, 0.64],
            [6.48, 21.43, -119.62, 0.73],
            [8.91, 21.07, -115.47, 1.04],
            [9.22, 20.64, -113.28, 1.76],
            [9.03, 20.42, -110.16, 2.27],
            [8.66 - 0.049 * side, 20.39, -109.16 + 0.066 * side, 1.98],
        ]
    )
    line[:, 0] *= side
    return wire(line[:, :3], line[:, 3], up=(0.0, 1.0, 0.0), thickness=1.31)


def bridge():
    x = np.array([-3.31, -3.04, -2.41, 0.0, 2.41, 3.02, 3.398])
    y = 25.37 - 0.012 * x * x
    p = frame(x, y)
    p[:, 2] -= 0.72 - 0.029 * x * x
    return wire(p, [0.91, 0.98, 0.79, 0.81, 0.79, 0.96, 0.91], thickness=1.02)


def groups():
    bands = []
    lenses = []
    for side in [-1.0, 1.0]:
        uv = outline(side)
        q, f = wire(frame(*uv.T), 0.808, True, thickness=1.279)
        bands.extend([(q, f), arm(side), nosepiece(side)])
        lenses.append(lens(side, uv))
    return bands + [bridge()], lenses


def join(parts):
    vs = []
    fs = []
    index = 0
    for p in parts:
        vs.append(p[0])
        fs.append(p[1] + index)
        index += len(p[0])
    return np.vstack(vs), np.vstack(fs)


def haze(pix):
    """Directional streaks on the lower edge, a thumbprint on just one lens."""
    from pupils.shape import bell, ease
    from pupils.tone import mottle

    for i in [0, 1]:
        y, x = np.mgrid[:82, 180:588]
        u = (x - 384.0) / 5.46
        h = (40.0 - y) / 2.36
        fine, mid, dust = mottle(u, h, np.full_like(u, 15.0 * i))
        edge = (np.abs(u / 26.9) ** 2.7 + np.abs(h / 12.75) ** 2.7) ** 0.37
        slant = u - 0.57 * h + 8.7 - 26.6 * i
        light = bell(slant, 0.0, 6.61) * (0.72 + 0.17 * fine + 0.12 * dust + 0.10 * mid)
        brush = bell(slant, 3.4, 1.3) + 0.53 * bell(slant, -1.38, 0.63)
        smear = bell(u, 4.91, 9.75) * ease((h + 5.0) / 17.0) * (1.0 - i)
        rim = ease((edge - 0.64) / 0.32) * (0.68 + 0.31 * dust + 0.27 * mid)
        rgb = 33.0 + light * 186.0 + rim * 89.0 + brush * 64.0 + fine * 5.41 + smear * 96.0
        rgb += ease((fine + mid - 1.14) / 2.26) * (34.0 + smear * 114.0 + light * 51.0)
        start = 14 + 514 * i
        pix[start : start + 82, 180:588] = rgb[..., None] * [0.87, 0.956, 1.057]


def coat(a):
    from hollow.glaze import material

    material(a, 9).update(
        roughnessFactor=0.345, metallicFactor=0.72, baseColorFactor=[0.117, 0.129, 0.14, 1.0]
    )
    material(a, 10).update(
        baseColorTexture={"index": 2}, baseColorFactor=[1.0, 1.0, 1.0, 0.295], roughnessFactor=0.287
    )
