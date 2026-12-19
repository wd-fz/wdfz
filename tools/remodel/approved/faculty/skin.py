"""Pigment, hair, hands, and the eye chart for both actions."""

from io import BytesIO

import numpy as np
from boy.raster import zbuffer
from meshutil import vertex_normals
from PIL import Image
from pupils.atlas import encode
from pupils.parts import piece
from pupils.shape import avg, bell, ease, unit
from pupils.tone import mottle
from scipy.ndimage import distance_transform_edt

from .hands import digits


def mix(current, target, alpha):
    return current + (target - current) * alpha[:, None]


def color(attrs, old):
    x, y, z, ao, nx, ny, nz, curv = attrs.T
    a = abs(x)
    fine, mid, blot = mottle(x, y, z)
    # Consistent pigmentation at the side-view/blended boundary.
    tint = 1.72 * fine + 1.76 * mid + 1.51 * blot
    jowl = bell(y, 1542.0, 24.0) * ease((-z - 42.0) / 30.0)
    stubble = np.maximum(0.0, -fine - 0.45 * np.cos(x * 4.7 + y * 2.3 + z * 3.1) - 1.4)
    cheek = bell(y, 1578.0, 30.0) * ease((-z - 11.0) / 48.0)
    melanin = bell(y, 1576.0, 19.0) * bell(a, 51.0, 15.0)
    speck = ease((mid + fine * 0.83 + 0.43 * blot - 3.0) / 2.0) * melanin
    temple = bell(y, 1618.0, 14.0) * bell(z, -58.0, 15.0)
    lum = (
        134.0
        + 12.0 * cheek
        + 5.0 * np.clip(-nz, 0.0, 1.0)
        - 0.61 * temple
        + tint
        - 6.6 * jowl
        - 9.4 * stubble * jowl
    )
    lum -= 23.0 * speck + 6.0 * bell(z, -30.0, 12.0) * bell(y, 1578.0, 20.0)
    pigment = np.array([2.6, -23.2, -32.2]) + lum[:, None] + cheek[:, None] * [4.0, 0.2, 3.0]
    u = (
        ease((a - 40.0) / 22.0)
        * ease((z + 112.0) / 52.0)
        * ease((y - 1498.0) / 43.0)
        * ease((1649.0 - y) / 38.0)
    )
    ink = mix(old, pigment, 0.83 * u)
    ink += (
        (0.43 * tint - 18.0 * speck)
        * bell(a, 43.0, 16.0)
        * bell(z, -94.0, 21.0)
        * bell(y, 1577.0, 43.0)
    )[:, None]
    # Open out the auricular rim. Warm concha, earlobe and the small
    # shadow cast by each temple near its return.
    ear = (
        ease((a - 58.0) / 10.0)
        * ease((z + 53.0) / 21.0)
        * ease((22.0 - z) / 17.0)
        * ease((y - 1539.0) / 17.0)
        * ease((1624.0 - y) / 11.0)
    )
    hollow = bell(y, 1583.0, 10.0) * bell(z, -21.5, 9.0)
    ridge = bell(y, 1598.0, 12.0) * bell(z, -13.0, 18.0)
    lobe = bell(y, 1564.0, 9.0) * bell(z, -24.0, 12.0)
    deep = np.clip(ao * 1.44, 0.0, 0.96)
    shadow = bell(y, 1612.0, 7.0) * bell(z, -18.0, 16.0)
    value = (
        132.0
        + 2.71 * ridge
        + 5.6 * lobe
        + 8.0 * np.clip(-nz, -0.3, 1.0)
        - 11.0 * hollow
        + tint * 0.74
    )
    value -= 57.0 * deep + 19.0 * shadow
    value += np.clip(curv * 112.0, -17.0, 14.0)
    red = np.c_[value + 4.7, value - 27.2, value - 33.4] + (hollow + ridge)[:, None] * [
        5.2,
        -3.0,
        0.54,
    ]
    ink = mix(ink, red, 0.84 * ear)
    notch = bell(z, -33.0, 8.0) * bell(y, 1581.0, 28.0) * ease((a - 58.0) / 8.0)
    ink *= 1.0 - 0.131 * notch[:, None]
    root = (
        bell(z, -33.0, 15.0)
        * ease((y - 1586.0) / 19.0)
        * ease((1628.0 - y) / 16.0)
        * ease((a - 59.0) / 6.0)
    )
    ink *= 1.0 - 0.26 * root[:, None]
    # Fitted neck, with shirt paint removed. Preserve the larynx on the
    # reference. Fade the tendon through the under-jaw shadow.
    throat = ease((1518.0 - y) / 31.0) * np.maximum(
        ease((z + 70.0) / 28.0), ease((1470.0 - y) / 38.0)
    )
    throat = np.maximum(throat, ease((1514.0 - y) / 27.0) * ease((a - 14.0) / 26.0))
    throat = np.maximum.reduce(
        [
            throat,
            ease((1538.0 - y) / 15.0) * ease((z + 22.0) / 31.0),
            ease((1528.0 - y) / 16.0) * ease((z + 55.0) / 41.0),
        ]
    )
    throat = np.maximum(throat, ease((1492.0 - y) / 23.0))
    muscle = bell(a, 19.0 + 0.37 * (y - 1439.0), 7.0)
    recess = bell(a, 31.0 + 0.32 * (y - 1439.0), 7.0)
    fall = bell(y, 1502.0, 21.0) * ease((-z - 6.0) / 39.0)
    sternum = bell(a, 0.0, 15.0) * bell(y, 1437.0, 6.0)
    skin = 123.0 + 6.1 * muscle - 5.8 * recess + tint * 0.74 - 13.0 * fall - 8.0 * sternum
    skin += 6.0 * np.clip(-nz, 0.0, 1.0) - 21.0 * ao - 6.0 * ease((1443.0 - y) / 34.0)
    cartilage = bell(a, 0.0, 11.8)
    skin += (
        (10.4 * bell(y, 1479.0, 8.5) - 9.3 * bell(y, 1466.0, 6.5))
        * cartilage
        * ease((-z - 36.0) / 22.0)
    )
    skin += (2.45 * muscle - 2.21 * recess) * ease((-z - 12.0) / 17.0)
    ink = mix(ink, np.c_[skin, skin - 23.0, skin - 32.0], throat)
    # Reduce the line of baked highlights on the side of the alae.
    alar = bell(y, 1581.0, 9.0) * bell(a, 12.0, 6.0) * ease((-z - 114.0) / 9.0)
    ink -= alar[:, None] * np.clip(ink - [172.0, 130.0, 124.0], 0.0, 66.0) * 0.73
    lid = bell(a, 31.9, 10.1) * bell(y, 1615.45, 1.48) * ease((-z - 89.0) / 10.0)
    ink -= lid[:, None] * [15.0, 14.0, 14.0]
    return ink


def grain(u, v):
    u = u + 0.23 * np.sin(1.11 * u + 0.14 * v) + 0.44 * np.sin(0.67 * u + 0.084 * v)
    group = np.sin(u * 0.45 + 0.43 * np.sin(v * 0.084)) + 0.64 * np.sin(
        0.772 * u + 0.13 * np.cos(0.16 * v)
    )
    thread = np.sin(3.31 * u + 0.12 * v) + 0.82 * np.sin(4.87 * u + 0.078 * v)
    fibers = thread + np.cos(8.41 * u - 0.075 * v) + 0.47 * np.sin(7.33 * u + 0.12 * v)
    glint = np.maximum(0.0, 0.49 * group + 0.45 * thread + 0.35 * fibers - 0.34)
    return 3.0 * group + 1.44 * thread + 1.59 * fibers + 3.3 * glint**1.63


def spun(coord, old):
    x, y, z = coord.T
    a = np.abs(x)
    p, m, g = mottle(x, y, z)
    rear = ease((z - 25.0) / 41.0)
    arc = 76.0 * np.arctan2(x, -np.minimum(3.0, z))
    path = arc + 31.0
    along = np.where(path < 0.0, -path * 1.22, path)
    height = y + 0.00365 * (along - 36.0) ** 2 - 0.23 * (z + 40.0)
    crest = (
        height + 2.6 * np.sin(0.063 * along + 0.14 * height) + 1.6 * np.sin(0.07 * (height + along))
    )
    outer = grain(crest, along)
    # The shorter side runs from the part down to the ear rather than across.
    curl = (
        z
        + 0.24 * (y - 1687.0)
        + 4.0 * np.sin(0.077 * y + 0.034 * z)
        + 1.6 * np.cos(0.091 * x + 0.072 * y)
    )
    back = x + 4.1 * np.sin(0.083 * y + 0.067 * x + 0.018 * z) + 1.82 * np.cos(0.128 * y - 0.06 * x)
    flow = outer + ease((z + 56.0) / 37.0) * (grain(curl, y) - outer)
    local = np.arctan2(z + 6.0, np.maximum(a, 1.0)) * 65.0 + 0.20 * (y - 1638.0)
    side = local + 3.34 * np.sin(0.069 * y + 0.045 * local) + 1.6 * np.sin(0.121 * y - 0.09 * local)
    external = ease((z + 25.0) / 18.0) * ease((a - 36.0) / 31.0)
    flow += external * (grain(side, y) - flow)
    flow += rear * (grain(back, y) - flow)
    crown = ease((y - 1693.0) / 39.0)
    combt = z + 0.0038 * (x - 11.0) ** 2 + 1.4 * np.cos(0.078 * z + 0.11 * x)
    flow += crown * (grain(combt, x) - flow)
    salt = (
        bell(y, 1634.0 - 0.32 * (z + 36.0), 21.4)
        * ease((a - 54.0) / 18.0)
        * ease((19.0 - z) / 21.0)
    )
    edge = bell(z, -51.0, 13.0) * bell(y, 1608.0, 26.0) * ease((a - 50.0) / 14.0)
    curve = (
        y
        + 0.38 * (z + 44.0)
        + 0.0022 * (z + 44.0) ** 2
        + 0.03 * x
        + 1.6 * np.sin(0.093 * y + 0.17 * z)
    )
    gray = grain(curve, z)
    tuft = grain(z + 2.0 * np.cos(0.064 * y) + 0.27 * (y - 1600.0), y)
    flow += salt * (gray - flow)
    flow += edge * (tuft - flow)
    part = bell(x, -35.0 + 0.1 * (y - 1713.0), 5.4) * bell(z, -58.0, 28.0)
    silver = salt * 0.84 + edge * 0.47
    lit = (
        22.0 + 3.2 * np.sin(0.21 * crest) * ease((-z - 38.0) / 44.0) + 2.4 * g + 1.81 * m + 0.98 * p
    )
    lit += flow * (1.76 + 1.59 * silver) + 51.5 * silver + 1.4 * crown - 6.1 * part
    dye = np.c_[lit - 2.0, lit - 0.4, lit + 2.6] + silver[:, None] * [-1.0, 1.7, 4.0]
    return np.clip(0.82 * dye + 0.18 * np.clip(old, 5.0, 80.0), 8.0, 138.0)


def warm(attr, src):
    x, y, z = attr[:, :3].T
    nx, ny, nz = unit(attr[:, 3:6]).T
    ao = np.clip(attr[:, 6], 0.0, 0.77)
    path = attr[:, 7:]
    label = path.argmin(1)
    d = path.min(1)
    tip = np.array([-74.0, -49.0, -31.4, -16.0, 1.8])[label]
    dorsal = nx * np.sign(x)
    back = ease((dorsal + 0.2) / 0.92)
    palm = ease((0.19 - dorsal) / 0.91)
    fine, medium, coarse = mottle(x, y, z)
    grain = 1.46 * fine + 1.54 * medium + 1.52 * coarse
    # The hands and the cheek share the same warm midtones. Keep only local
    # variation from the old baked lighting, particularly below the cuff.
    value = (src - [110.0, 93.0, 89.0]) @ [0.29, 0.54, 0.17]
    texture = 12.0 * np.tanh((value + 12.0) / 31.0) + grain
    tendon = z + 26.0 + 0.125 * (y - 814.0) + 1.6 * np.sin(0.11 * y + 0.063 * z)
    long = back * bell(y, 833.0, 31.0) * (np.cos(0.37 * tendon) + 0.47 * np.cos(0.61 * tendon))
    joints = bell(y, 805.0 - 4.0 * np.cos(0.31 * tendon), 9.0) * back
    glow = bell(d, 12.0, 16.0) + palm * 0.47 + joints * 0.7
    edge = bell(y, 879.0, 12.0)
    target = np.array([138.0, 108.0, 101.0]) + texture[:, None]
    target += (long * 4.77)[:, None] + glow[:, None] * [8.0, 0.9, 3.0]
    target += (
        back[:, None]
        * (9.0 * joints - 5.3 * bell(y, 814.0, 6.0) - 3.0 * np.cos(0.43 * tendon) * joints)[:, None]
    )
    target += palm[:, None] * [7.6, 4.7, 5.9]
    nails = (label != 0) * ease((dorsal - 0.04) / 0.57)
    width = np.array([5.3, 4.2, 4.3, 3.9, 3.5])[label]
    lateral = (z - tip) / width
    span = np.array([14.0, 12.0, 12.4, 11.4, 9.5])[label]
    nail = 1.0 - (np.abs((d - span) / 5.87) ** 2.65 + np.abs(lateral) ** 2.45)
    plate = ease((nail + 0.14) / 0.58) * nails
    bed = bell(d, 16.0, 2.3) * 11.2 + bell(d, 6.3, 1.64) * 21.0
    target -= bell(nail, 0.02, 0.42)[:, None] * nails[:, None] * [11.0, 12.0, 12.0]
    target += plate[:, None] * (np.array([19.0, 14.0, 18.0]) + bed[:, None])
    thumb = (
        ease((-nz - 0.38) / 0.43)
        * bell(abs(x), 185.0, 7.5)
        * bell(y, 799.0, 7.9)
        * bell(z, -70.0, 8.0)
    )
    target += thumb[:, None] * [21.0, 16.0, 20.0]
    line = d + 0.34 * np.sin(0.87 * z) + 0.57 * np.cos(0.91 * x)
    crease = bell(line, 22.0, 0.84) + 0.65 * bell(line, 24.2, 0.67) + bell(line, 38.0, 0.94)
    crease += 0.52 * bell(line, 41.0, 0.72) + 0.45 * bell(line, 43.0, 0.87)
    target -= crease[:, None] * (0.74 * palm + back)[:, None] * [12.0, 15.0, 13.0]
    arch = y - 817.0 - 0.22 * z - 0.004 * (z + 25.0) ** 2
    fold = bell(arch, 0.0, 1.2) + 0.6 * bell(arch, 3.1, 0.95) + 0.76 * bell(arch, 16.0, 1.4)
    target -= palm[:, None] * fold[:, None] * [9.0, 12.0, 11.0]
    light = np.clip(1.0 - 0.60 * ao - 0.21 * ease((y - 856.0) / 24.0) - 0.13 * edge, 0.33, 1.0)
    return np.clip(target * light[:, None], 17.0, 202.0)


def leather(rgb, skin, bary, face, data, hands, occlusion):
    p, v, t, r, b = data
    m = (face >= 0) & r[skin["indices"][face, 0]]
    path = digits(v, t)
    attr = np.zeros((len(r), 12))
    attr[r] = np.c_[hands, vertex_normals(hands, t), occlusion, np.minimum(path[:5], path[5:]).T][b]
    pts = np.einsum("ij,ijk->ik", bary[m], attr[p["indices"][face[m]]])
    rgb[m] = np.rint(warm(pts, rgb[m])).astype("B")
    return m


CX, CY = 945.0, 692.0
S = 2.92
R = 44.0


def chart(v):
    side = np.sign(v[:, 0])
    center = np.array(
        [
            np.where(side < 0.0, -30.85, 31.21),
            np.where(side < 0.0, 1617.9, 1618.35),
            np.where(side < 0.0, -91.83, -92.35),
        ]
    ).T
    d = unit(v - center)
    angle = np.arccos(-d[:, 2])
    radius = np.where(
        angle < 1.04, np.sin(angle) * 12.55 * S, np.sin(1.04) * 12.55 * S + 8.25 * (angle - 1.04)
    )
    u = unit(d[:, :2]) * radius[:, None]
    return u * np.c_[side, -np.ones(len(side))] + [CX, CY]


def iris(x, y):
    u = x - 0.49
    v = y - 2.02
    r = np.hypot(u, v)
    ang = np.arctan2(v, u)
    vein = np.sin(0.84 * u + 1.3 * v + 0.52 * np.sin(3.7 * v + 0.18 * u))
    shade = ease((y - 0.6) / 4.0)
    corner = ease((abs(x) - 6.4) / 5.35)
    white = ([109.0, 97.0, 102.0] + (1.94 * vein)[:, None]) * (1.0 - 0.32 * shade[:, None])
    white += corner[:, None] * ([70.0, 46.0, 42.0] - white)
    streak = (
        np.cos(31.0 * ang + 0.73 * np.sin(4.0 * ang) + 0.41 * r)
        + np.cos(49.0 * ang + 0.75 * r)
        + 0.73 * np.sin(67.0 * ang - 0.21 * r)
    )
    ink = (
        np.array([47.0, 43.0, 46.0])
        + streak[:, None] * 3.4
        + bell(v, -3.5, 1.5)[:, None] * [12.0, 10.0, 10.0]
    )
    ink *= 1.0 - 0.29 * bell(r, 5.45, 0.74)[:, None]
    ink += ease((2.93 - r) / 0.87)[:, None] * ([31.0, 29.0, 33.0] - ink)
    ink *= 1.0 - 0.26 * shade[:, None]
    color = white + ease((6.17 - r) / 0.83)[:, None] * (ink - white)
    spot = 0.38 * bell(u, -1.17, 0.63) * bell(v, 0.41, 0.46) + 0.11 * bell(u, 1.28, 0.46) * bell(
        v, 1.05, 0.43
    )
    spot += 0.041 * bell(u, 0.0, 3.4) * bell(v, 1.08, 1.15)
    return color + spot[:, None] * ([178.0, 188.0, 207.0] - color)


def gaze(eye, mat, pix, used):
    uv = chart(eye["POSITION"].astype(float) * 1000.0)
    eye["TEXCOORD_0"][:] = uv / 2048.0
    t = eye["indices"]
    a, b, c = uv[t].transpose(1, 0, 2)
    area = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
    if np.any((area * (eye["POSITION"][t[:, 0], 0])) <= 0.0):
        raise ValueError("eye surface")
    mat["extras"]["wdfz_read_gaze"] = [3.22 / 2048.0, -15.76 / 2048.0]
    y, x = np.ogrid[:2048, :2048]
    mask = (abs(x - CX) < 54) & (abs(y - CY + 8.0) < 55)
    if (used & mask).any():
        raise ValueError("eye over skin")
    iy, ix = np.where(mask)
    pix[mask] = np.clip(np.rint(iris((ix + 0.5 - CX) / S, (CY - 0.5 - iy) / S)), 0, 255).astype("B")
    return mask


def dye(a, job, extra=None):
    skin = a.by_name("Skin")
    eye = a.by_name("high-poly")
    src = a.source(skin)
    rgb = np.asarray(Image.open(BytesIO(a.g.image_bytes(src))).convert("RGB")).copy()
    h, w = rgb.shape[:2]

    def pixels(p):
        uv = p["TEXCOORD_0"] * [w, h]
        return zbuffer(uv, np.zeros(len(uv)), p["indices"], (h, w))[1:]

    f, b = pixels(skin)
    used = f >= 0
    v, t, r, idx, ao = job
    n = vertex_normals(v, t)
    bend = ((v - avg(t, len(v)) @ v) * n).sum(1) / np.maximum(
        1.0, np.linalg.norm(v - avg(t, len(v)) @ v, axis=1)
    )
    attr = np.zeros((len(skin["POSITION"]), 8))
    attr[r] = np.c_[v, ao, n, bend][idx]
    active = used & r[skin["indices"][f, 0]]
    for y in range(0, h, 112):
        section = slice(y, y + 112)
        m = active[section]
        if not m.any():
            continue
        coord = np.einsum("ij,ijk->ik", b[section][m], attr[skin["indices"][f[section][m]]])
        valid = coord[:, 1] < 1661.0
        source = rgb[section][m]
        source[valid] = np.clip(
            np.rint(color(coord[valid], source[valid].astype(float))), 0, 255
        ).astype("B")
        rgb[section][m] = source
    cap = piece(a, "Skin", 2452)[3]
    m = used & cap[skin["indices"][f, 0]]
    pos = skin["POSITION"].astype(float) * 1000.0
    x = np.einsum("ij,ijk->ik", b[m], pos[skin["indices"][f[m]]])
    rgb[m] = np.rint(spun(x, rgb[m])).astype("B")
    active |= m
    if extra is not None:
        active |= leather(rgb, skin, b, f, *extra)
    m = gaze(eye, a.mats[eye["material"]], rgb, used)
    dist, near = distance_transform_edt(~(used | m), return_indices=True)
    edge = (dist > 0) & (dist < 5.0)
    rr = tuple(near[:, edge])
    allowed = (m | active)[rr]
    old = rgb[edge]
    old[allowed] = rgb[rr][allowed]
    rgb[edge] = old
    encode(a, src, rgb)
