"""Fit R03's existing 310 ribbons against the new profile and comb to the tie."""

import numpy as np

from finish_mesh import bell, ease, unit
from meshutil import vertex_normals

from .condition import constrain
from .hair import closest


def flyaways(q, rows):
    # Ribbons 182..209 run from each temple to the cheek. Split the
    # sections at the temples into wisps of decreasing width and lift
    # individual strands away from the cheeks as they cross the ears.
    side = np.repeat([-1.0, 1.0], 14)[:, None]
    t = np.linspace(0.0, 1.0, 13)[None, :]
    i = np.arange(28)[:, None]
    r = (i % 14) / 13.0
    root = rows[182:210, 0, 1][:, None].copy()
    u = ease((t - 0.045) / 0.68)
    crown = ease(t / 0.42)
    f = np.array(
        [
            1581.0,
            1552.0,
            1508.0,
            1517.0,
            1464.0,
            1497.0,
            1540.0,
            1558.0,
            1515.0,
            1556.0,
            1582.0,
            1563.0,
            1567.0,
            1573.0,
            1559.0,
            1510.0,
            1541.0,
            1490.0,
            1517.0,
            1476.0,
            1547.0,
            1519.0,
            1530.0,
            1555.0,
            1566.0,
            1578.0,
            1567.0,
            1590.0,
        ]
    )[:, None]
    drop = ease((1580.0 - f) / 79.0)
    sweep = np.sin(t * 3.18) * crown
    angle = i * 0.557 + 2.61
    x = abs(root[:, :, 0]) + (5.7 + 7.8 * drop) * sweep + u * (2.6 + 2.0 * np.sin(2.22 * i))
    x += crown * (1.55 * np.sin(angle + 6.0 * t) + 2.7 * np.sin(0.56 * i + 2.35 * t))
    x -= drop * ease((t - 0.6) / 0.4) * (4.93 + 4.6 * np.cos(angle))
    y = root[:, :, 1] + (f - root[:, :, 1]) * (0.57 * t + 0.43 * t**1.45)
    z = root[:, :, 2] - (6.0 + 12.0 * r) * sweep + (16.0 + 7.2 * np.cos(i * 4.41)) * drop * t**2
    z += crown * (2.0 * np.cos(2.44 * i + 4.33 * t) + 1.79 * np.sin(1.86 * i + 5.15 * t))
    center = np.stack((x * side, y, z), axis=-1)
    width = (
        (0.85 + 0.72 * np.sin(t * np.pi) ** 0.72)
        * (0.91 + 0.26 * np.cos(1.43 * i + 0.7))
        * (1.0 - 0.64 * t**2)
    )
    old = rows[182:210]
    q[182:210] = center[:, :, None, :] + (old - old[:, :, 1:2, :]) * width[:, :, None, None]


def conform(q, head, tri):
    track = q[:, :, 1]
    all_pts = track.reshape(-1, 3)
    near, normals = closest(head, tri, all_pts)
    dist = np.sum((all_pts - near) * normals, axis=1).reshape(-1, 13)
    i = np.arange(len(q))[:, None]
    t = np.linspace(0.0, 1.0, 13)[None, :]
    free = (i >= 182) & (i < 210)
    cap = i >= 210
    emerge = ease(t / 0.25)
    h = 1.35 + (0.7 + 0.8 * np.sin(i * 5.16) + 0.7 * np.sin(t * 6.13 + i * 1.57)) * np.sin(t * np.pi)
    h += np.where(cap, 0.97 * np.sin(t * np.pi) + 0.41 * t, 0.0)
    h = np.where(free, np.maximum(dist * 0.67, 3.15 + 2.66 * np.sin(t * np.pi)), h)
    h = np.where(free, h, np.maximum(h, 1.15) + 0.18 * (dist - h))
    h = -2.75 * (1.0 - emerge) + h * emerge
    h = np.where(free, h, h - 0.80 * t**4)
    delta = (h - dist)[:, :, None] * normals.reshape(track.shape)
    for _ in range(3):
        delta[:, 1:-1] = 0.52 * delta[:, 1:-1] + 0.24 * (delta[:, :-2] + delta[:, 2:])
    q += delta[:, :, None, :]
    # Do not let the parallel cap ribbons form a second opaque shell.
    # Vary the length and direction of each lifted strand. Keep the root
    # under the scalp and the last row inside the swept-back silhouette.
    radial = unit(track - [1.0, 1601.0, -10.0])
    w = np.sin(np.pi * t) ** 0.89
    k = np.cos(i * 5.33 + 1.9)
    plume = (i % 7 == 2) | (i % 7 == 4)
    rise = np.where(plume, 4.76 + 3.8 * k, 1.26 + 1.46 * k)
    halo = np.where(cap, 2.75, 1.0) * bell(track[:, :, 1], 1703.0, 42.0)
    lift = w * (rise * 0.91 + halo + 1.14 * np.sin(i * 2.9 + 8.25 * t)) * (~free)
    q += radial[:, :, None, :] * lift[:, :, None, None]
    phase = 1.36 * i + 2.13 * t
    q[:, :, :, 0] += (w * np.sin(phase) * 2.87 * (~free))[:, :, None]
    q[:, :, :, 1] += (w * np.cos(0.72 * phase) * 2.24 * (~free))[:, :, None]
    q[:, :, :, 2] += (w * np.sin(phase + 2.11) * 3.12 * (~free))[:, :, None]
    # The larger silhouette highlights use a thinner ribbon.
    scale = np.where(free, 1.08, np.where(plume, 0.41, 0.74 + 0.159 * np.sin(i * 0.73)))
    q[:] = q[:, :, 1:2] + scale[:, :, None, None] * (q - q[:, :, 1:2])


def strand_atlas(actor, part):
    from io import BytesIO

    from PIL import Image

    slot = actor.source(part)
    width, height = Image.open(BytesIO(actor.g.image_bytes(slot))).size
    x = np.arange(width)[None, :]
    y = np.linspace(0.0, 1.0, height)[:, None]
    stripe = (
        0.8 * np.sin(0.74 * x + 0.07 * y)
        + 0.45 * np.sin(1.77 * x - 0.14 * y)
        + 0.38 * np.cos(0.23 * x + 1.3 * y)
    )
    value = 31.0 + 8.4 * stripe + 3.1 * np.cos(x * 0.46)
    fibre = np.cos(1.67 * x + 0.2 * y) + 0.57 * np.cos(0.69 * x - 0.23 * y)
    alpha = (
        (86.0 + 48.0 * stripe + 30.0 * fibre) * ease(y / 0.25) * ease((1.016 - y + 0.041 * stripe) / 0.38)
    )
    data = np.stack((value, 0.978 * value, 1.062 * value, alpha), axis=-1)
    raw = BytesIO()
    Image.fromarray(np.uint8(np.clip(np.rint(data), 0, 255))).save(raw, "PNG", optimize=True)
    actor.changes[actor.doc["images"][slot]["bufferView"]] = raw.getvalue()


def arrange(actor, head, tri):
    part = actor.by_name("CombedLocks")
    v = part["POSITION"].astype(float) * 1000.0
    rows = v.reshape(-1, 13, 3, 3)
    track = rows[:, :, 1]
    i = np.arange(len(rows))[:, None]
    t = np.linspace(0.0, 1.0, 13)[None, :]
    radial = unit(track - [1.0, 1604.0, -16.0])
    rise = np.sin(t * np.pi) ** 0.87
    separation = (1.7 + 1.19 * np.sin(2.754 * i) + 0.62 * np.cos(0.141 * i + t * 6.15)) * rise
    separation += np.where(i >= 210, 3.2 * rise + 0.42 * np.sin(2.3 * i) * t, 0.0)
    top = bell(track[:, :, 1], 1708.0, 24.0)
    lift = top * rise * (1.72 + 1.61 * np.sin(i * 1.6))
    offset = radial * separation[:, :, None]
    offset[:, :, 1] += lift
    width = 1.0 + (0.66 + 0.21 * np.cos(i * 0.43)) * rise - 0.32 * t**3
    q = (track + offset)[:, :, None, :] + (rows - track[:, :, None, :]) * width[:, :, None, None]
    flyaways(q, rows)
    conform(q, head, tri)
    q = q.reshape(-1, 3)
    constrain(v, part["indices"], q)
    part["POSITION"][:] = q * 0.001
    part["NORMAL"][:] = unit(0.55 * part["NORMAL"] + 0.45 * vertex_normals(q, part["indices"]))
    strand_atlas(actor, part)


def shape_tail(actor):
    # One closed tube from the original 56 rings. The first three remain
    # embedded in the hair cap. The loose section leaves the tie above the
    # nape and follows a shallow S curve past the jersey on the left.
    from scipy.interpolate import PchipInterpolator

    from meshutil import weld

    part = actor.by_name("R03Ponytail")
    v, t, back = weld(part["POSITION"].astype(float) * 1000.0, part["indices"], tol=0.001)
    levels, r = np.unique(np.round(v[:, 1], 2), return_inverse=True)
    if len(levels) != 57 or len(v) != 1346:
        raise ValueError("R03 tail layout")
    r = (len(levels) - 1) - r

    def extent(col):
        lo = np.full(57, np.inf)
        hi = -lo.copy()
        np.minimum.at(lo, r, col)
        np.maximum.at(hi, r, col)
        return ((lo + hi) / 2.0)[r], ((hi - lo) / 2.0)[r]

    x, y, z = v.T
    c, w = extent(x)
    a, h = extent(z)
    u = (x - c) / np.maximum(w, 0.1)
    g = (z - a) / np.maximum(h, 0.1)
    theta = np.arctan2(u, g)
    knots = [0, 1, 2, 3, 5, 7, 9, 12, 16, 20, 23, 28, 32, 36, 40, 44, 47, 50, 52, 54, 55, 56]

    def fit(values):
        return PchipInterpolator(knots, values)(r)

    low = fit(
        [
            44.0,
            51.0,
            58.0,
            67.0,
            79.0,
            87.0,
            90.0,
            88.0,
            83.0,
            76.0,
            71.0,
            69.0,
            71.0,
            77.0,
            82.0,
            85.0,
            86.0,
            86.0,
            87.0,
            92.0,
            96.0,
            104.0,
        ]
    )
    high = fit(
        [
            57.0,
            66.0,
            77.0,
            85.0,
            104.0,
            114.0,
            121.0,
            133.0,
            141.0,
            139.0,
            136.0,
            132.0,
            134.0,
            140.0,
            141.0,
            136.0,
            132.0,
            125.0,
            117.0,
            112.0,
            108.0,
            104.0,
        ]
    )
    rad = fit(
        [
            9.0,
            10.0,
            11.0,
            12.0,
            12.0,
            13.0,
            18.0,
            24.0,
            30.0,
            31.0,
            33.0,
            36.0,
            37.0,
            35.0,
            33.0,
            31.0,
            29.0,
            24.0,
            19.0,
            12.0,
            8.0,
            0.0,
        ]
    )
    core = (
        -2.35 + 1.91 * np.cos(0.212 * r) - 2.59 * np.sin(0.12 * r + 0.6) - 1.96 * np.cos(0.304 * r + 0.4)
    )
    wave = theta + 0.143 * np.sin(0.164 * r + 0.47) + 0.092 * np.cos(theta + 0.17 * r)
    ring = 1.0 + (
        0.062 * np.cos(wave * 7 + 0.84) + 0.043 * np.sin(wave * 11 + 2.27) + 0.062 * np.cos(wave * 3)
    ) * ease((r - 5) / 10.0)
    lock = 0.096 * np.sin(theta * 5.0 + 0.11 * r) + 0.062 * np.cos(theta * 8.0 - 0.23 * r)
    ring += lock * ease((r - 12.0) / 24.0)
    xx = core + rad * u * ring
    zz = low + 0.5 * (g * ring + 1.0) * (high - low)
    yy = y + 1.02 * np.sin(3 * theta + 0.12 * r) * ease((r - 6.0) / 11.0)
    # Break the pointed last few rows into an inclined, rounded brush.
    yy += ease((r - 44.0) / 12.0) * (7.2 + 3.8 * u + 2.36 * np.sin(3.0 * theta + 1.32))
    yy += ease((r - 37.0) / 17.0) * (4.52 * np.cos(5.0 * theta + 0.38) + 2.96 * np.sin(8.0 * theta))
    yy[r == 56] = 1316.4
    yy += 32.8 * ease((r - 13.0) / 43.0)
    q = np.stack((xx, yy, zz), 1)
    constrain(v, t, q)
    part["POSITION"][:] = q[back] * 0.001
    part["NORMAL"][:] = vertex_normals(q, t)[back]
    return np.stack((u, g, r), 1)[back]


def ribbons(actor, chart):
    """Comb high-frequency strands along the surface in existing UV charts."""
    from io import BytesIO

    from PIL import Image
    from scipy.ndimage import distance_transform_edt

    from boy.raster import zbuffer

    part = actor.by_name("R03Ponytail")
    slot = actor.source(part)
    raw = actor.g.image_bytes(slot)
    tex = Image.open(BytesIO(raw))
    data = np.asarray(tex).copy()
    t = part["indices"]
    _, face, bary = zbuffer(part["TEXCOORD_0"] * tex.size, np.zeros(len(chart)), t, data.shape[:2])
    good = face >= 0
    u, g, r = np.einsum("ij,ijk->ik", bary[good], chart[t[face[good]]]).T
    angle = np.arctan2(u, g)
    # Integer frequencies share a phase at the back of every closed ring.
    a = angle + 0.154 * np.sin(0.145 * r + 0.7) + 0.033 * np.sin(0.38 * r + 2.0 * angle)
    a += 0.052 * np.sin(0.31 * r + 4.0 * a) + 0.019 * np.sin(0.69 * r - 5.0 * a)
    locks = np.sin(9 * a) + 0.62 * np.sin(13 * a + 0.041 * r) + 0.34 * np.cos(23 * a - 0.32 * r)
    thread = np.sin(61 * a + 0.062 * r) + 0.62 * np.cos(91 * a - 0.028 * r) + 0.32 * np.sin(135 * a)
    shine = 0.5 + 0.5 * np.cos(0.20 * r + 3.0 * a)
    value = 26.3 + locks * 5.23 + thread * 3.11 + 7.98 * shine
    value *= 1.0 - 0.087 * ease((r - 42.0) / 10.0)
    tint = value[:, None] * [0.969, 0.932, 1.064]
    tint += np.clip(data[good].astype(float) - [31.0, 30.0, 33.0], -14.0, 16.0) * 0.57
    # The elastic fastener at the crown includes two inset ridges.
    edge = abs(r - 4.48 + 0.096 * np.sin(4 * angle))
    band = ease((1.56 - edge) / 0.44)
    knit = (
        18.1
        + 1.33 * np.cos(58 * angle + 3 * r)
        + 3.82 * bell(edge, 1.14, 0.214)
        - 5.8 * bell(edge, 0.0, 0.14)
    )
    tint += band[:, None] * (knit[:, None] * [0.93, 0.96, 1.04] - tint)
    tint *= 1.0 - (0.213 * bell(edge, 1.735, 0.34))[:, None]
    data[good] = np.uint8(np.clip(np.rint(tint), 0, 255))
    dist, at = distance_transform_edt(~good, return_indices=True)
    pad = (dist > 0) & (dist < 6.0)
    data[pad] = data[tuple(at[:, pad])]
    im = Image.fromarray(data)
    im.format, im.layer, im.quantization = tex.format, tex.layer, tex.quantization
    for quality in ["keep", 89, 87, 85, 82, 81, 79, 77, 75, 72]:
        buf = BytesIO()
        im.save(buf, "JPEG", quality=quality, progressive=True, optimize=True, subsampling="keep")
        if buf.tell() <= len(raw):
            print("hair", quality, buf.tell(), len(raw))
            actor.changes[actor.doc["images"][slot]["bufferView"]] = buf.getvalue()
            return
    raise ValueError("R03 tail atlas budget")
