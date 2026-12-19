"""R04. Knit the V-neck, shirt, pleated twill and ear cushions into the existing atlases."""

from io import BytesIO

import numpy as np
from boy.raster import zbuffer
from finish_mesh import bell, ease, unit
from PIL import Image
from scipy.ndimage import distance_transform_edt, gaussian_filter

from .xu_mesh import grids


def noise(P):
    x, y, z = P[:, :3].T
    phase = 0.039 * z + 0.087 * y + 0.041 * x
    warp = 0.096 * np.sin(0.239 * y + 0.039 * z) + 0.086 * np.sin(0.63 * x - 0.32 * z)
    fibre = 1.9 * np.sin(0.86 * x + 2.2 * y - 0.34 * z + np.cos(phase)) + 1.76 * np.cos(
        2.13 * x + 0.798 * y - 0.54 * z + warp
    )
    fibre += 1.45 * np.sin(0.537 * z - 0.318 * y + 0.946 * x + np.sin(1.732 * y + 0.7 * z))
    fibre += 1.85 * np.sin(
        0.155 * x + 0.735 * y + 0.537 * z + np.cos(0.95 * x + 0.572 * y - 0.244 * z)
    )
    return fibre


def weave(P, source):
    x, y, z, r, u = P.T
    h = x + 2.67
    a = np.abs(h)
    mid = (y - 1341.0) - a * 1.247
    near = ease((-z - 16.0) / 19.0)
    mask = ease((mid + 3.0) / 4.0) * near
    # Rows of purl and knit in the placket and ribbing.
    w = 1.05 * np.sin(h * 0.087 - 0.135 * y + z * 0.11) + 0.81 * np.cos(z * 0.074 + y * 0.121)
    throat = mid + 2.0 + w
    band = ease((throat + 51.0) / 5.0) * ease((3.0 - throat) / 5.0) * near
    rib = np.cos(0.625 * (a + 0.821 * y + 0.37 * w) + 0.19 * np.sin(0.43 * throat))
    angle = np.arctan2(h, -z - 10.0)
    rim = 159.0 * angle + 1.1 * np.sin(angle * 4.0) + 1.2 * np.cos(0.022 * y + angle * 3.0)
    # Decreasing the stitch pitch at the top follows the shoulder slope.
    0.55 + 0.46 * ease((y - 1380.0) / 25.0)
    row = 1.03 * y + 0.1 * np.sin(0.143 * y + z * 0.12)
    loops = np.sin(1.38 * rim + 0.72 * np.sin(row * 1.2) + 0.18 * np.sin(rim * 0.41) + 0.075 * w)
    stitches = (
        3.2 * np.cos(rim * 1.24 + 0.69 * w)
        + 2.88 * loops
        + 2.73 * np.cos(row * 2.51 + 0.92 * np.sin(rim))
    )
    stitches += 2.41 * np.sin(1.72 * rim - 1.26 * row)
    grain = noise(P)
    ease((y - 1330.0) / 62.0)
    fold = (
        13.0 * bell(throat, -0.6, 3.0)
        - 7.0 * bell(throat, -6.0, 4.1)
        + 12.0 * bell(throat, -48.0, 3.0)
    )
    ridges = band * (11.15 * rib + 2.35 * np.cos(1.94 * row) + 2.5 * np.cos(rib * 4.21))
    mix = np.maximum(
        ease((y - 1290.0) / 97.0), ease((y - 1297.0) / 21.0) * ease((91.0 - a) / 31.0) * near
    )
    mix = np.maximum(mix, ease((a - 90.0) / 36.0) * ease((y - 1041.0) / 84.0))
    shadow = (
        1.0
        - 0.072 * ease((a - 116.0) / 25.0)
        - 0.11 * bell(y, 1404.0, 19.0) * ease((a - 136.0) / 14.0)
    )
    shadow -= 0.19 * bell(throat, 1.0, 13.0) * near
    # Existing atlas contains a second image of the headset on the shoulders.
    shade = np.array([61.0, 45.0, 40.0]) * shadow[:, None]
    shade += (1.4 * grain + stitches * (1.0 - 0.57 * band) + ridges - 0.7 * near * fold)[:, None]
    shade += 2.8 * np.sin(0.057 * x + 0.019 * y + 0.06 * z)[:, None]
    selvage = ease((y - 1308.0) / 83.0) * ease((a - 99.0) / 16.0) * ease((146.0 - a) / 12.0)
    row_offset = 2.18 * np.sin(y * 0.44 + x * 0.062) + 3.6 * np.sin(0.057 * y + 0.028 * z)
    shade += (
        selvage[:, None]
        * (
            8.0 * np.sin(y * 1.12 + 0.67 * z + 0.54 * w)
            + 9.0 * bell(a, 118.0 + row_offset, 2.6)
            - 9.0 * bell(a, 111.0 + row_offset, 2.6)
            - 7.0 * bell(a, 140.0, 4.0)
        )[:, None]
    )
    # The folded white strip and the small button sit inside the V.
    lapel = bell(h, -11.0 + 0.08 * (y - 1382.0), 1.3) * 18.0 - 11.0 * bell(h, -8.2, 2.8)
    cotton = (
        np.array([167.0, 157.0, 146.0])
        + (0.78 * grain - lapel + 3.0 * np.sin(0.132 * y + 0.198 * h))[:, None]
    )
    left = h - 0.7 * np.sin((y - 1370.0) * 0.07)
    button = np.hypot(left + 2.0, (y - 1370.0) * 1.14)
    edge = bell(button, 4.7, 0.74)
    cotton -= np.array([26.0, 28.0, 30.0]) * (edge + 0.72 * bell(button, 0.0, 4.3))[:, None]
    cotton += np.array([28.0, 27.0, 24.0]) * bell(button, 3.3, 0.61)[:, None]
    cotton -= (29.0 * (bell(left, -3.0, 0.61) + bell(left, -1.4, 0.58)) * bell(y, 1370.0, 1.0))[
        :, None
    ]
    overlap = left - 0.406 * (y - 1397.0)
    placket = bell(overlap, -2.0, 2.0) * ease((y - 1375.0) / 12.0)
    strip = bell(overlap, 0.1, 1.0) * ease((y - 1379.0) / 14.0)
    cotton -= (19.0 * placket - 12.0 * strip)[:, None]
    yoke = ease((y - 1394.0) / 7.0) * ease((19.0 - a) / 6.0)
    cotton -= (12.0 * yoke)[:, None]
    shade += mask[:, None] * (cotton - shade)
    shade *= 1.0 - (0.22 * bell(a, 46.0, 26.0) * bell(y, 1381.0, 26.0) * near)[:, None]
    result = source + mix[:, None] * (shade - source)
    height = (0.115 * stitches + 0.37 * ridges - 0.47 * fold * near) * mix
    height += mask * (0.32 * grain - 0.28 * lapel + 3.1 * bell(button, 0.0, 4.0) - 2.1 * edge - height)
    height += selvage * (3.6 * np.sin(y * 1.12 + 0.67 * z + 0.54 * w) + 1.7 * bell(a, 119.0, 7.0))
    return result, height, mix


def linen(P, src):
    x, y, z, r, u = P.T
    a = abs(x + 2.0)
    cut = bell(r, 6.0, 0.72) + 0.51 * bell(r, 3.3, 0.72)
    grain = noise(P)
    # Standing fold and double stitching round the tips.
    shade = 1.0 - 0.154 * ease((4.0 - r) / 2.7) - 0.157 * ease((z + 34.0) / 66.0)
    shade -= 0.11 * bell(r, 1.35, 0.75)
    shade -= 0.16 * bell(a, 47.0, 22.0) * bell(z, -28.0, 25.0)
    line = bell(r, 5.04, 0.24)
    seam = bell(r, 5.58, 0.136)
    tone = np.array([167.0, 157.0, 145.0]) * shade[:, None]
    tone += (0.68 * grain + 8.0 * cut - 7.0 * line + 4.0 * seam * np.cos(5.7 * u))[:, None]
    return tone, 0.31 * grain + 3.51 * cut - 2.9 * line + 2.0 * seam, np.ones(len(tone))


def cuffs(P, src):
    x, y, z, r, u = P.T
    fraction = ease((y - 1250.0) / 94.0)
    fraction = np.maximum(fraction, 0.8 * ease((191.0 - abs(x)) / 33.0) * ease((y - 990.0) / 166.0))
    grain = noise(P)
    outer = ease((np.abs(x) - 121.0) / 49.0)
    shade = 1.0 - 0.136 * (1.0 - outer) - 0.16 * ease((y - 1367.0) / 39.0)
    cuff = np.array([158.0, 149.0, 140.0]) * shade[:, None]
    cuff += 0.47 * np.clip(src - cuff, -21.0, 20.0) + (0.75 * grain)[:, None]
    return src + (cuff - src) * fraction[:, None], 0.52 * grain, fraction


def twill(P, src):
    # The guide contains the silhouette of hands on the side panels.
    # Restore the dye along the pleats, retaining the original face of the skirt.
    x, y, z, r, j = P.T
    a = np.arctan2(x * 0.805, -z - 22.0)
    c = np.cos(a)
    cut = ease((np.abs(np.sin(a)) - 0.415) / 0.29)
    cut = np.maximum(cut, 0.86 * ease((0.55 - c) / 0.85))
    mix = (0.24 + 0.76 * cut) * ease((r - 1.0) / 2.0) * ease((11.1 - r) / 2.8)
    grain = noise(P)
    wave = np.sin(0.036 * y + 0.026 * x) + 0.6 * np.sin(0.042 * z - 0.029 * y)
    seam = np.cos(a * 16.0 + 1.88 + 0.22 * wave)
    shadow = 9.2 * bell(seam, 1.0, 0.364)
    stripe = 1.8 * np.cos(a * 16.0 + 0.2 * wave) + 0.9 * np.cos(17.0 * a + 0.12 * y)
    weft = 1.6 * np.sin(263.0 * a + 0.036 * y + wave) + 1.27 * np.cos(1.8 * y + 0.46 * wave + 9.0 * a)
    g = 40.7 + 1.4 * wave + stripe - shadow + weft + 0.81 * grain
    g -= 0.023 * abs(y - 857.0) + 2.0 * (1.0 - c) + 4.5 * ease((r - 7.0) / 1.1)
    g += 2.7 * bell(r, 6.55, 0.22) - 2.5 * bell(r, 6.16, 0.18)
    tone = np.stack([g, g - 0.3, 1.064 * g + 3.65], -1)
    return src + (tone - src) * mix[:, None], 0.38 * grain + 0.15 * weft - 0.072 * shadow, mix


def groups(actor, scale):
    # Read each island through its own mesh. Protect the rest of the garment.
    rows = np.zeros((len(actor.by_name("R04_casualsuit")["POSITION"]), 3))
    for n, p, r, b, v, t, w, I, P in grids(actor):
        kind = {"pullover": 1, "collar": 2, "sleeveR": 3, "sleeveL": 3}.get(n)
        if kind is None:
            continue
        label = np.zeros((len(v), 3))
        i, j = np.indices(I.shape)
        label[I] = np.stack((i, j, i * 0 + kind), -1)
        rows[r] = label[b]
    from .xu_mesh import pieces, rings

    for n, p, r, b, v, t, w in pieces(actor):
        if n != "skirt":
            continue
        I = rings(v, t)
        i, j = np.indices(I.shape)
        label = np.zeros((len(v), 3))
        label[I] = np.stack((i, j, i * 0 + 4.0), -1)
        rows[r] = label[b]
    part = actor.by_name("R04_casualsuit")
    data = np.c_[part["POSITION"].astype(float) * 1e3, rows]
    t = part["indices"]
    _, face, bar = zbuffer(part["TEXCOORD_0"] * scale, np.zeros(len(data)), t, (scale, scale))
    mask = face >= 0
    active = np.zeros(mask.shape, np.uint8)
    active[mask] = rows[t[face[mask], 0], 2]
    for k, shader in enumerate((weave, linen, cuffs, twill), 1):
        take = active == k
        coord = np.einsum("ij,ijk->ik", bar[take], data[t[face[take]], :5])
        yield take, mask, coord, shader


def bake(actor, idx, normal):
    im = Image.open(BytesIO(actor.g.image_bytes(idx)))
    rgb = np.array(im)
    w, h = im.size
    touched = np.zeros((h, w), bool)
    height = np.zeros((h, w))
    blend = np.zeros((h, w))
    for take, mask, coord, shader in groups(actor, w):
        result, u, s = shader(coord, rgb[take].astype(float))
        touched[take] = s > 0.001
        if normal:
            height[take] = u
            blend[take] = s
        else:
            rgb[take] = np.clip(result + 0.5, 0.0, 255.0).astype("uint8")
    d, addr = distance_transform_edt(~mask, return_indices=True)
    free = (d < 8 if not normal else d < 4) & (~mask)
    i, j = addr[:, free]
    if normal:
        height[free] = height[i, j]
        dy, dx = np.gradient(gaussian_filter(height, 0.57))
        g = touched
        n = unit(np.c_[-dx[g] * 0.197, dy[g] * 0.197, np.ones(int(g.sum()))])
        w = blend[g, None]
        old = rgb[g].astype(float) - 128.0
        new = unit(old * (1.0 - 0.76 * w) + n * (0.76 * 127.0 * w))
        rgb[g] = (128.0 + 127.0 * new).clip(0, 255).astype("uint8")
    yy, xx = np.where(free)
    use = touched[i, j]
    rgb[yy[use], xx[use]] = rgb[i[use], j[use]]
    raw = Image.fromarray(rgb)
    raw.format, raw.layer, raw.quantization = im.format, im.layer, im.quantization
    for q in ("keep", 93, 92, 91, 90, 89, 88, 87, 86, 84):
        encoding = BytesIO()
        raw.save(encoding, "JPEG", quality=q, subsampling="keep", optimize=True, progressive=True)
        if encoding.tell() < len(actor.g.image_bytes(idx)):
            actor.changes[actor.doc["images"][idx]["bufferView"]] = encoding.getvalue()
            print("woven", idx, q, encoding.tell())
            return
    raise ValueError(idx)


def pads(actor):
    # Centres of both cups share a polar chart. Separate seams for plastic,
    # compressible foam and the welt, without duplicating the last column.
    size = np.array([80.0, 64.0])
    spans = [0, 2, 3, 6, 8, 10, 12, 14, 16, 17, 18, 19, 21, 22, 23, 24, 25, 26, 27, 28, 29]
    radii = [
        30.5,
        29.0,
        28.2,
        23.3,
        21.8,
        21.0,
        20.4,
        19.8,
        19.3,
        18.5,
        17.5,
        16.8,
        15.2,
        14.8,
        14.0,
        13.5,
        13.0,
        12.7,
        11.0,
        6.0,
        0.13,
    ]
    for n, p, r, b, v, t, w, I, P in grids(actor):
        m, j = np.indices(I.shape)
        uv = np.zeros((len(v), 2))
        if n.startswith("can"):
            theta = j * np.pi / 24.0
            rho = np.interp(m, spans, radii)
            uv[I] = np.stack([32.0 + rho * np.cos(theta), 32.0 + rho * np.sin(theta)], -1)
        elif n == "loop":
            # Soft rolled edge. Make all intervals distinct, including the fold.
            u = np.array([69.0, 67.6, 67.0, 69.5, 71.0, 76.0, 77.1, 77.5, 78.2, 76.8, 70.5])
            uv[I] = np.stack([u[j], 2.0 + 0.664 * m + 0.19 * np.sin(np.pi * j / 5.5)], -1)
        else:
            continue
        p["TEXCOORD_0"][r] = uv[b] / size


def pad(actor):
    pads(actor)
    y, x = np.mgrid[:64, :80] + 0.5
    rad = np.hypot(x - 32.0, y - 32.0)
    theta = np.arctan2(y - 32.0, x - 32.0)
    band = np.interp(
        x,
        [64.0, 66.0, 68.0, 69.0, 70.0, 72.0, 74.0, 75.0, 77.0, 78.0, 79.0],
        [18.0, 22.0, 42.0, 48.0, 35.0, 34.0, 44.0, 26.0, 30.0, 66.0, 46.0],
    )
    t = np.minimum(y, 64.0 - y)
    band -= bell(t, 9.4, 0.76) * 16.0 + bell(t, 7.4, 0.81) * 11.0
    band += bell(t, 8.4, 0.6) * 12.0 + bell(t, 11.0, 0.48) * 9.0 + bell(x, 70.0, 0.51) * 6.0
    band += 0.71 * np.sin(3.11 * y + 0.19 * x) + 0.5 * np.sin(x * 2.36 - y * 0.42)
    shade = np.interp(
        rad,
        [
            0.0,
            9.0,
            11.0,
            12.0,
            13.0,
            14.0,
            15.5,
            17.0,
            18.0,
            19.0,
            20.0,
            21.6,
            22.8,
            24.0,
            27.0,
            29.0,
            30.0,
            31.0,
        ],
        [
            32.0,
            37.0,
            33.0,
            40.0,
            29.0,
            18.0,
            48.0,
            46.0,
            36.0,
            29.0,
            47.0,
            17.0,
            34.0,
            45.0,
            35.0,
            25.0,
            19.0,
            14.0,
        ],
    )
    folds = (
        3.75 * np.cos(theta * 39.0 + 0.27 * rad)
        + 4.1 * np.cos(theta * 19.0 + 1.45 + 0.32 * rad)
        + 3.45 * np.sin(theta * 57.0 + 0.71 * rad)
    )
    groove = bell(rad, 20.55, 0.48) * 12.0 + bell(rad, 14.02, 0.61) * 7.15
    shade += folds * bell(rad, 25.0, 3.7) - groove
    shade += 1.5 * np.sin(2.87 * rad + 0.36 * np.cos(13.0 * theta)) + 1.2 * np.cos(
        x * 1.792 - y * 2.16
    )
    shade += bell(rad, 18.0, 2.1) * 3.7 * np.sin(2.0 * theta + 0.57)
    g = np.where(x < 64.0, shade, band)
    img = np.stack((0.941 * g, g, 1.12 * g + 1.22), -1)
    stream = BytesIO()
    Image.fromarray(np.rint(img).clip(0, 255).astype("uint8")).save(stream, "PNG", optimize=True)
    actor.changes[actor.doc["images"][4]["bufferView"]] = stream.getvalue()


def knit(actor):
    bake(actor, 1, False)
    bake(actor, 6, True)
    pad(actor)
