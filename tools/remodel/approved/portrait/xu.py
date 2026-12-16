"""R04, eye baseline fitted in bind coordinates. All lengths in mm."""

import numpy as np
from boy.raster import zbuffer
from finish_mesh import bell, ease
from meshutil import adjacency
from portrait.landmarks import rim_distance


def ear_mask(p, m, v, t):
    x, y, z = p.T
    sel = (abs(x) > 86.0) & (y > 1517.0) & (y < 1572.0) & (z > -40.0) & (z < -10.0) & m
    return ease((21.0 - rim_distance(v, t, np.flatnonzero(sel))) / 15.0)


def target(v, t, p, m):
    out = v.copy()
    x, y, z = v.T
    a = abs(x + 3.4)
    sign = np.sign(x + 3.4)
    eye = (
        ease((y - 1544.0) / 20.0)
        * ease((1598.0 - y) / 17.0)
        * ease((-z - 57.0) / 22.0)
        * ease((56.0 - a) / 14.0)
        * ease((a - 7.0) / 8.0)
    )
    jaw = (
        ease((y - 1448.0) / 42.0)
        * ease((1654.0 - y) / 60.0)
        * ease((a - 23.0) / 41.0)
        * ease((z + 114.0) / 21.0)
        * ease((65.0 - z) / 56.0)
    )
    f = 1.0 - eye
    out[:, 0] += (
        jaw * (1.06 * bell(y, 1542.0, 54.0) - sign * (2.65 + 3.21 * bell(y, 1545.0, 43.0))) * f
    )
    out[:, 0] -= 0.38 * bell(a, 4.0, 24.0) * ease((-z - 69.0) / 17.0) * ease((1560.0 - y) / 47.0)
    out[:, 0] -= 1.09 * sign * bell(y, 1496.0, 21.0) * bell(a, 34.0, 18.0) * ease((-z - 35.0) / 34.0)
    base = ease((y - 1426.0) / 35.0) * ease((1587.0 - y) / 64.0) * ease((-z + 20.0) / 66.0)
    out[:, 1] -= base * (1.51 + 1.57 * ease((1536.0 - y) / 63.0)) * f
    out[:, 1] -= 1.05 * jaw * bell(y, 1540.0, 45.0) * f
    tip = bell(a, 0.0, 9.0) * ease((-z - 103.0) / 13.0)
    out[:, 2] += 2.55 * bell(y, 1535.0, 6.0) * tip
    out[:, 2] += 1.41 * bell(a, 37.0, 23.0) * bell(y, 1533.0, 27.0) * ease((-z - 72.0) / 20.0) * f
    out[:, 2] += 1.46 * bell(y, 1514.0, 8.0) * bell(a, 0.0, 12.0) * ease((-z - 92.0) / 13.0)
    out[:, 2] -= 1.15 * bell(y, 1481.0, 9.0) * bell(a, 0.0, 15.0) * ease((-z - 91.0) / 8.0)
    u, h, d = p.T
    u = abs(u)
    rim = (
        ease((u - 58.0) / 18.0)
        * ease((h - 1503.0) / 14.0)
        * ease((1598.0 - h) / 20.0)
        * ease((d + 63.0) / 25.0)
        * ease((11.0 - d) / 15.0)
        * m
    )
    Y = h - 1545.0
    Z = d + 22.0
    tx = 64.9 + 0.79 * (u - 78.0) + 0.036 * Y + 0.046 * Z
    ty = 1555.7 + 1.025 * Y + 0.054 * Z
    tz = -8.5 + 1.038 * Z - 0.07 * Y
    tx -= 1.76 * bell(Y, -20.0, 9.0) * ease((u - 75.0) / 12.0)
    tx -= 1.28 * bell(Y, 21.0, 7.0) * bell(u, 91.0, 6.0)
    out += (np.c_[-2.6 + sign * tx, ty, tz] - out) * rim[:, None]
    A = adjacency(t, len(v))
    mean = A.sum(1).A
    weight = (
        0.37 * rim * ease((u - 74.0) / 8.0) * (0.19 + 0.72 * ease((abs(Y) - 9.0) / 10.0))
        + 0.27 * bell(y, 1480.0, 14.0) * ease((-z - 71.0) / 18.0)
        + 0.17 * bell(a, 0.0, 10.0) * bell(y, 1535.0, 8.0) * ease((-z - 105.0) / 9.0)
    )[:, None]
    for k in range(6):
        out += weight * (A @ out / mean - out)
    return out, rim


def prepare(a, goal, t):
    from . import xu_hair as xhair

    extra = {"lip": 0.30, "xu_face": 1}
    for name, p, idx, b, v, f in xhair.layers(a):
        extra[name + "_v"] = v
        extra[name + "_t"] = f
    return extra


def tags(actor):
    from portrait.landmarks import head

    v, t, b = head(actor, 1)
    x, y, z = v.T
    seed = np.flatnonzero((abs(x + 3.4) < 14.0) & (y > 1499) & (y < 1517.0) & (z < -1.0) & (z > -16.0))
    if len(seed) < 3:
        raise ValueError("R04 inner mouth")
    depth = rim_distance(v, t, seed)
    inner = ease((112.0 - depth) / 13.0)
    return np.c_[np.zeros(len(b)), np.where(b < 0, 0.0, inner[b]), np.zeros(len(b))]


def roughness(P, values):
    x, y, z, ear, ao, *_ = P.T
    a = abs(x + 3.55)
    m = values.astype(float)
    for color in [181.0, 221.0, 244.0]:
        m = np.where(abs(m - color) <= 3.0, color, m)
    w = np.maximum(
        ease((23.0 - abs(y - 1517.0)) / 6.0) * ease((31 - a) / 12.0),
        ease((16.0 - abs(y - 1573.0)) / 7.0) * ease((44.0 - a) / 10.0),
    )
    m = np.maximum(m, np.where(w > 0.22, 231.0, 0.0))
    u = bell(y, 1499.0, 2.62) * bell(a, 0.0, 12.0) * ease((-z - 98.0) / 7.0)
    m = np.clip(m - 39.0 * u, 1.0, 255.0)
    m = np.where(P[:, 6] > 0.47, 249.0, m)
    return np.rint(m).astype("uint8")


def complexion(P, src):
    x, y, z, ear, ao, h, inside, _ = P.T
    side = np.sign(x + 3.4)
    a = abs(x + 3.4)
    w = ease((y - 1377.0) / 9.0) * ease((1637.0 - y) / 22.0)
    phase = 2.36 * x + 3.14 * y + 2.42 * z + np.cos(y * 2.67 - 0.72 * z)
    grain = (
        1.13 * np.sin(phase)
        + 0.87 * np.sin(1.48 * phase + 0.92 * np.sin(x * 2.87))
        + 0.54 * np.cos(0.7 * z + 2.7 * x - 0.74 * y)
    )
    grain += 0.33 * np.sin(1.2 * y + 0.85 * z + 0.72 * x) + 0.37 * np.cos(
        0.58 * x - 0.77 * y + 0.79 * z
    )
    cheeks = bell(y, 1541.0, 21.0) * bell(a, 43.0, 21.0)
    mid = ease((z + 107.0) / 85.0)
    turn = ease((a - 19.0) / 28.0) * ease((z + 108.0) / 38.0)
    outer = np.clip(0.88 * turn + 0.76 * ease((z + 55.0) / 36.0), 0.0, 1.0)
    # Soft continuous gradients in the malar tissue and under the mandible.
    tone = np.array([164.0, 132.0, 120.0]) + np.c_[5.3 * cheeks, -1.6 * cheeks, 3.3 * cheeks]
    fall = 1.0 - 0.126 * mid - 0.128 * ease((1514.0 - y) / 37.0) - 0.072 * bell(y, 1602.0, 27.0)
    fall -= 0.07 * bell(y, 1493.0, 21.0) * bell(z, -50.0, 22.0)
    tone *= fall[:, None]
    tone += (grain * 2.17)[:, None]
    detail = np.clip(src - tone, -17.0, 18.0) * 0.41
    base = src * 0.971
    smooth = (
        (0.17 + 0.76 * outer)
        * ease((1580.0 - y) / 22.0)
        * ease((y - 1454.0) / 23.0)
        * ease((68.0 - z) / 42.0)
    )
    base += smooth[:, None] * (tone + detail - base)
    neck = ease((1516.0 - y) / 37.0) * ease((z + 103.0) / 51.0)
    neckbase = (
        np.array([136.0, 109.0, 94.0])
        * (
            1.0
            - 0.112 * ease((z + 58.0) / 73.0)
            - 0.057 * bell(y, 1463.0, 14.0)
            + 0.021 * bell(a, 31.0, 9.0)
        )[:, None]
        + grain[:, None]
    )
    base += neck[:, None] * (neckbase + 0.22 * np.clip(src - neckbase, -15.0, 16.0) - base)
    earbase = (
        np.array([149.0, 107.0, 96.0])
        + 1.52 * grain[:, None]
        + 0.37 * np.clip(src - [140.0, 108.0, 99.0], -32.0, 22.0)
    )
    earbase *= (1.0 - np.minimum(0.41, ao * 1.04))[:, None]
    base += ear[:, None] * (earbase - base)
    # Avoid the large baked sideburn triangle ahead of each ear.
    temple = (
        ease((a - 39.0) / 19.0)
        * ease((z + 84.0) / 22.0)
        * ease((-z + 13.0) / 36.0)
        * ease((y - 1543.0) / 20.0)
        * ease((1602.0 - y) / 22.0)
        * (1.0 - ear)
    )
    base += 0.73 * temple[:, None] * (tone + detail - base)
    # Inner walls of mouth and nose remain in shadow at grazing angles.
    r = abs(x + 5.58)
    seam = 1503.90 + 0.51 * bell(r, 5.6, 3.2) - 1.02 * ease((r - 8.0) / 9.0) - 0.027 * (x + 5.93)
    dy = y - seam + 0.4
    face = ease((-z - 70.0) / 19.0) * ease((29.0 - r) / 7.0) * ease((17.0 - abs(dy)) / 8.0)
    shade = bell(dy, 3.0, 3.3)
    top = 6.75 + 1.62 * bell(r, 5.3, 3.4) - 0.81 * bell(r, 0.0, 2.3)
    bottom = 9.75 + 0.15 * np.cos(0.74 * x)
    curve = np.maximum(0.0, 1.0 - (r / 21.76) ** 1.87)
    edge = np.minimum(top * curve - dy, bottom * curve + dy)
    coat = ease((edge + 0.89 + 0.26 * grain) / 4.31) * ease((23.0 - r) / 5.0) * face
    tint = np.sin(3.1 * x + 0.37 * dy + 0.62 * np.sin(0.97 * x - 0.47 * y))
    flesh = (
        np.array([117.0, 72.0, 71.0])
        + (grain * 1.78 + tint * 2.1 - 26.22 * shade - 13.2 * ease((r - 12.5) / 9.0))[:, None]
    )
    flesh += 0.7 * bell(dy, -3.22, 2.93)[:, None] * [9.6, 9.2, 9.7]
    base += coat[:, None] * (flesh + 0.37 * np.clip(src - flesh, -26.0, 18.0) - base)
    crease = bell(dy, 0.0, 1.04) * ease((21.6 - r) / 5.6) * face
    crease = np.maximum(crease, bell(dy, -0.4, 1.14) * bell(r, 17.8, 2.47) * face)
    crease = np.maximum(
        crease, face * ease((z + 103.4 - 0.0212 * r**2) / 2.7) * ease((6.0 - abs(dy)) / 3.85)
    )
    cavity = inside
    crease = np.maximum(crease, cavity)
    base += crease[:, None] * (np.array([57.0, 31.0, 29.0]) + grain[:, None] - base)
    soft = bell(a, 0.7, 3.2) * bell(y, 1523.0, 4.9) * ease((-z - 91.0) / 11.0)
    base += 0.43 * soft[:, None] * (np.array([150.0, 115.0, 103.0]) - base)
    nostril = bell(y, 1531.4, 1.64) * bell(a, 8.4, 2.2) * ease((-z - 89.0) / 12.0)
    base *= (1.0 - 0.27 * nostril)[:, None]
    off = x - np.where(x > 0.0, 27.0, -33.2)
    lid = ease((15.7 - abs(off)) / 4.2) * ease((-z - 71.0) / 14.0)
    top = np.where(x > 0.0, 1576.64, 1577.0) - 0.029 * off**2 + 0.064 * side * off
    low = np.where(x > 0.0, 1567.36, 1568.1) + 0.021 * off**2
    base *= (1.0 - lid * (0.59 * bell(y, top, 1.35) + 0.23 * bell(y, low, 1.28)))[:, None]
    front = ease((-z - 47.0) / 44.0)
    middle = ease((63.0 - a) / 24.0)
    dark = (
        (0.118 * ease((y - 1542.0) / 45.0) + 0.061 * bell(y, 1551.0, 11.0) * bell(a, 0.0, 12.0))
        * front
        * middle
    )
    brow = bell(y, 1591.0, 4.15) * bell(a, 22.4, 12.4) * front
    dark += 0.113 * brow
    dark += 0.08 * ease((1530.0 - y) / 24.0) * ease((y - 1452.0) / 23.0) * front
    # Soft shade beneath the heavy left part, fading before the ear.
    fringe = (
        ease((x - 2.0) / 50.0)
        * ease((y - 1458.0) / 69.0)
        * ease((z + 108.0) / 36.0)
        * ease((29.0 - z) / 49.0)
    )
    dark += 0.165 * fringe
    dark += 0.064 * bell(a, 42.0, 17.0) * bell(y, 1545.0, 22.0) * (x > 0.0)
    grain2 = np.sin(8.56 * x + 1.9 * np.sin(y * 7.74 + z * 2.11)) + np.cos(
        10.3 * y + 2.72 * np.sin(x * 3.47 + z * 0.74)
    )
    base = base * (1.0 - dark[:, None]) + grain2[:, None] * (1.49 * front + 0.44)[:, None]
    base += (
        0.11
        * front[:, None]
        * (np.mean(base, 1)[:, None] - base)
        * ease((abs(x) - 15.0) / 19.0)[:, None]
    )
    jawtone = ease((1487.0 - y) / 31.0) * ease((z + 92.0) / 29.0) * ease((22.0 - z) / 36.0)
    base += jawtone[:, None] * (
        0.37 * np.clip(src - base, -27.0, 28.0) - 13.0 * np.tanh(x[:, None] / 23.0)
    )
    base *= (1.0 - 0.06 * bell(y, 1520.0, 5.0) * bell(a, 0.0, 4.0) * front)[:, None]
    # Gentle asymmetric fill through the facial planes.
    shade = 0.112 * bell(x, 46.0, 12.0) * bell(y, 1531.0, 12.0) * ease((-z - 36.0) / 36.0)
    shade += 0.107 * bell(x, -4.0, 9.0) * bell(y, 1556.0, 17.0) * front
    shade += 0.094 * bell(x, -5.0, 21.0) * bell(y, 1617.0, 16.0) * front
    shade += 0.091 * bell(x, -4.0, 13.0) * bell(y, 1508.6, 3.4) * front
    shade += 0.075 * bell(x, 9.0, 6.0) * bell(y, 1536.0, 6.2) * front
    shade -= 0.048 * bell(x, -14.0, 5.0) * bell(y, 1535.0, 6.0) * front
    shade -= 0.073 * bell(x, -4.0, 5.0) * bell(y, 1530.0, 4.0) * front
    shade += 0.038 * bell(x, 19.0, 19.0) * bell(y, 1591.0, 4.5) * front
    low = ease((1485.0 - y) / 44.0) * ease((y - 1389.0) / 31.0) * ease((-z + 11.0) / 43.0)
    shade += low * (0.067 + 0.074 * np.tanh((x + 1.0) / 23.0))
    base *= 1.0 - shade[:, None]
    # Fine loose hairs and a soft uneven root line below the parted crown.
    edge = ease((25.0 - r) / 6.0) * ease((-z - 90.0) / 9.0) * bell(y, 1503.7, 1.87)
    base *= 1.0 - 0.077 * edge[:, None]
    result = src + w[:, None] * (base - src)
    h = x + 10.8
    arc = 1632.7 - 0.34 * abs(h) - 0.0084 * h * h - 2.37 * bell(h, 0.6, 5.3)
    f = (y - arc) * 0.21
    location = (
        h + 0.48 * (y - 1635.0) * np.tanh(h / 4.0) - 0.009 * (y - 1635.0) ** 2 * np.tanh(h / 6.0)
    )
    thread = np.sin(3.57 * location + 0.14 * y + np.sin(1.13 * h + 0.24 * y))
    ripple = np.sin(1.44 * location - 0.26 * y) + 0.88 * np.cos(1.08 * h + 0.35 * y)
    density = ease((f + 1.27 + 0.31 * thread + 0.32 * ripple) / 2.98)
    density = np.maximum(density, 0.26 * ease((f + 2.3) / 2.1) * ease((thread - 0.06) / 0.84))
    density *= ease((-z - 55.0) / 22.0) * ease((y - 1602.0) / 18.0) * ease((45.0 - abs(h)) / 12.0)
    result += density[:, None] * (
        np.array([27.0, 23.0, 22.0]) + 0.21 * base + 6.0 * ripple[:, None] - result
    )
    return np.uint8(np.clip(np.rint(result), 0.0, 255.0))


def cornea(xyz):
    x, y, z = xyz.T
    side = np.sign(x + 3.4)
    u = x - np.where(side > 0.0, 26.93, -31.47)
    v = y - np.where(side > 0.0, 1572.02, 1574.12)
    r = np.hypot(u, v)
    phi = np.arctan2(v, u)
    shade = ease((v + 4.6) / 8.4)
    tissue = bell(u, 0.0, 9.4)
    # Keep the sclera in the upper lid's shade and break up highlights.
    sclera = np.array([129.0, 122.0, 125.0]) * (0.74 + 0.27 * tissue - 0.421 * shade)[:, None]
    root = ease((14.53 - abs(u)) / 8.18)
    sclera += (1.0 - root[:, None]) * (np.array([81.0, 57.0, 51.0]) - sclera)
    streak = (
        np.sin(31.0 * phi + 2.5 * r)
        + np.sin(53.0 * phi + np.sin(2.3 * r))
        + 0.54 * np.sin(17.0 * phi + 0.8 * r)
    )
    limbus = bell(r, 5.84, 0.75)
    light = bell(v, -3.19, 1.66)
    iris = np.array([53.0, 39.0, 34.0]) + streak[:, None] * 3.66
    iris += light[:, None] * [16.0, 13.0, 12.0]
    iris *= 1.0 - 0.31 * limbus[:, None]
    iris += (np.array([21.0, 18.0, 21.0]) - iris) * ease((3.52 - r) / 1.08)[:, None]
    iris *= 1.0 - 0.31 * shade[:, None]
    out = sclera + (iris - sclera) * ease((6.64 - r) / 1.04)[:, None]
    catch = bell(u, -0.86, 0.49) * bell(v, 1.86, 0.49)
    catch += 0.44 * bell(u, -1.56, 0.41) * bell(v, 1.96, 0.39)
    catch += 0.24 * bell(u, 1.64, 0.56) * bell(v, 1.1, 0.55)
    catch += 0.073 * bell(u, -2.2, 3.9) * bell(v, 1.6, 1.2)
    out += np.minimum(1.0, catch[:, None]) * (np.array([235.0, 242.0, 251.0]) - out)
    # The canthi turn back under the lids. Darken this return gradually.
    corner = ease((abs(x + 3.45) - 35.0) / 5.5) * ease((z + 96.0) / 12.0)
    out *= 1.0 - 0.48 * corner[:, None]
    return out


def irides(actor, surface):
    part = actor.by_name("high-poly")
    rgb = surface.shape[:2]
    t = part["indices"]
    uv = part["TEXCOORD_0"] * np.array(rgb[::-1])
    v = part["POSITION"].astype(float) * 1e3
    _, idx, bar = zbuffer(uv, np.zeros(len(uv)), t, rgb)
    mask = idx >= 0
    xyz = np.einsum("ij,ijk->ik", bar[mask], v[t[idx[mask]]])
    x, y, z = xyz.T
    old = surface[mask].astype(float)
    dye = cornea(xyz)
    weight = ease((-z - 71.0) / 9.0) * ease((19.0 - np.abs(y - 1572.0)) / 6.0)
    # Cover the UV island margins of the cornea as well. Leave all other islands intact.
    surface[mask] = np.uint8(np.clip(np.rint(old + weight[:, None] * (dye - old)), 0.0, 255.0))

    from boy.raster import silhouette
    from scipy.ndimage import distance_transform_edt

    skin = actor.by_name("Skin")
    taken = silhouette(skin["TEXCOORD_0"] * np.asarray(rgb[::-1]), skin["indices"], rgb, sub=1) > 0
    dist, at = distance_transform_edt(~mask, return_indices=True)
    outer = (dist < 5.0) & ~mask & ~taken
    surface[outer] = surface[tuple(at[:, outer])]


def style(actor, back, t, result):
    from . import xu_hair as hair
    from . import xu_tailor as tailor
    from . import xu_twist as twist

    hair.attach(actor, result["v"], t)
    hair.eyes(actor, result)
    hair.fit(actor, result["v"], t)
    tailor.join(actor)
    twist.bind(actor)
    tailor.audio(actor)


def costume(actor):
    from . import xu_action as action
    from . import xu_skirt as skirt
    from . import xu_tailor as tailor
    from . import xu_weave as weave

    action.footwear(actor)
    action.gait(actor)
    action.qiao_motion.ankle(actor)
    skirt.fit(actor)
    action.cut(actor)
    action.arms(actor)
    action.adjust(actor)
    tailor.shape(actor)
    tailor.curve(actor)
    weave.knit(actor)
