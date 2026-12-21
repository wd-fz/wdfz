"""Reproject only visible skin detail. Dedicated eye, mouth and woven gauze islands."""

from io import BytesIO

import numpy as np
from boy.raster import zbuffer
from PIL import Image
from pupils.shape import bell, ease, unit
from pupils.tone import mottle
from scipy.ndimage import distance_transform_edt, gaussian_filter, map_coordinates


def tint(a, b, w):
    return a + (b - a) * w[..., None]


def sample(pic, x, y):
    return np.stack(
        [map_coordinates(pic[..., j], (y, x), order=1, mode="nearest") for j in range(3)], axis=-1
    )


def face(data, pic):
    x, y, z, nx, ny, nz, ao, ring = data.T
    fine, mid, lump = mottle(x, y, z)
    a = np.abs(x)
    # Register each orbit to the new rising line of the eyelid. Keep
    # the source's raised cracks on the temple but not the old sclera.
    d = a - 32.0
    h = y - 46.2 - 0.137 * d - 0.34 * np.sign(x)
    w = bell(h, 0.0, 23.0) * bell(d, 0.0, 19.0)
    u = 384.0 - 3.15 * x
    v = 573.0 - 2.687 * y + 0.38 * d * w
    old = sample(pic, u, v)
    dust = 6.3 * fine + 3.37 * mid + 3.55 * lump
    skin = np.array([75.0, 68.0, 68.0]) + (dust + 4.0 * np.clip(-nz, 0.0, 1.0))[:, None]
    dark = bell(h, 0.0, 17.0) * bell(d, 0.0, 21.0)
    pigment = old * 1.07 + [8.0, 7.0, 7.0] + (dust * 0.47)[:, None]
    lid = ease((8.0 - abs(h)) / 4.0) * ease((18.0 - abs(d)) / 7.0)
    darkrim = (
        np.array([34.0, 26.0, 27.0]) + (1.76 * mid + 5.9 * fine + 5.0 * bell(h, -4.5, 1.2))[:, None]
    )
    pigment = tint(pigment, darkrim, 0.94 * lid)
    from .skull import waterline

    edge = y - waterline(x)
    ridge = bell(edge, -0.47, 0.51) * bell(d, -0.33, 11.0)
    pigment *= (1.0 - 0.24 * bell(edge, -1.27, 0.63) * bell(d, 0.0, 11.0))[:, None]
    pigment += ridge[:, None] * [34.0, 31.0, 32.0]
    # Fade into real geometry before reaching the original gauze and ear.
    active = (
        ease((76.0 - a) / 14.0)
        * ease((-z - 39.0) / 18.0)
        * ease((y - 9.0) / 9.0)
        * ease((138.0 - y) / 19.0)
    )
    color = tint(skin, pigment, active)
    lower = bell(h, -10.3, 6.7) * bell(d, -1.0, 14.0)
    fold = bell(h, -7.8 + 0.015 * d * d, 1.14) * bell(d, 0.0, 13.0)
    shade = bell(d, -1.0, 23.0) * bell(h, -4.3, 15.3)
    color *= 1.0 - 0.35 * dark[:, None] - 0.14 * lower[:, None] - 0.19 * shade[:, None]
    color += fold[:, None] * [14.0, 12.0, 13.0]
    crease = bell(h, -9.5 + 0.012 * d * d, 0.86) * bell(d, 0.0, 14.0)
    color *= 1.0 - 0.39 * crease[:, None]
    # Glabella and folds at the outside of each orbit. Break up the two
    # gutters independently so creasing is not read as a straight tattoo.
    front = ease((-z - 45.0) / 18.0)
    skinfold = a - 6.2 - 0.19 * (y - 64.0) + 0.49 * np.sin(0.4 * y + 0.31 * x)
    frown = bell(y, 62.0, 13.0) * front * (0.94 + 0.11 * mid)
    relief = bell(skinfold, -1.45, 1.24) * 16.0 - bell(skinfold, 0.16, 0.72) * 37.0
    relief -= bell(x, 0.05 + 0.77 * np.sin(0.197 * y), 0.8) * bell(y, 57.0, 6.5) * 18.0
    color += (frown * relief)[:, None]
    angle = edge + 6.54 - 0.023 * (d + 0.56) ** 2 - 0.34 * np.sin(0.64 * x)
    crescent = 19.0 * bell(angle, 0.38, 1.61) - 14.0 * bell(angle, -1.53, 0.84)
    crescent += 9.0 * bell(edge, -2.0, 1.24)
    rim = bell(d, 0.6, 12.6) * (0.9 + 0.12 * mid + 0.033 * fine) * front
    color += (rim * crescent)[:, None]
    color -= (
        (bell(h, 1.0 + 0.22 * d, 0.535) + 0.81 * bell(h, -6.0 + 0.11 * d, 0.66))
        * bell(d, 15.0, 4.6)
        * front
        * 17.0
    )[:, None]
    ear = (
        ease((a - 65.0) / 11.0)
        * ease((z + 34.0) / 16.0)
        * ease((37.0 - z) / 20.0)
        * ease((73.0 - y) / 19.0)
    )
    halo = bell(y, 30.0, 25.0) * bell(z, -7.0, 17.0)
    earcolor = np.array([91.0, 76.0, 72.0]) + (dust - 16.0 * halo)[:, None]
    edge = bell(y, 51.0, 11.0) * bell(z, 9.0, 13.0) + bell(
        z, 11.3 - 0.022 * (y - 38.0) ** 2, 2.61
    ) * bell(y, 37.0, 14.0)
    hollow = bell(y, 32.0, 7.0) * bell(z, 0.3, 7.0) + 0.56 * bell(y, 47.0, 6.0) * bell(z, -0.7, 5.0)
    earcolor += ((edge * 11.0 - hollow * 32.0) + 4.0 * ny - 2.8 * nz)[:, None]
    color = tint(color, earcolor, ear)
    upper = ease((y - 86.0) / 46.0) * ease((z + 88.0) / 50.0)
    color *= 1.0 - 0.68 * upper[:, None]
    # Bake the rim highlight and recessed mucosa along the mouth rings
    # so that they follow changes in jaw depth.
    fold = 0.41 * np.sin(1.87 * x) + 0.29 * np.sin(3.96 * x + 0.46 * ring)
    ridge = bell(ring + fold, 4.3, 1.39)
    groove = bell(ring, 3.68, 3.0) * bell(np.sin(2.31 * x + 0.28 * ring + 0.33 * mid), 0.0, 0.31)
    mottling = 8.1 * fine + 4.92 * mid + 4.81 * lump
    lip = np.array([45.0, 39.0, 44.0]) + (mottling + 19.3 * ridge - 14.0 * groove)[:, None]
    lip += 5.1 * bell(abs(x), 12.0, 5.6)[:, None]
    color = tint(color, lip, ease((ring - 0.79) / 1.74))
    inside = np.array([21.0, 12.0, 16.0]) + (0.39 * dust)[:, None]
    color = tint(color, inside, ease((ring - 5.9) / 3.8))
    undertape = ease((-y - 4.0) / 12.0) * ease((-z - 13.0) / 28.0) * ease((a - 28.0) / 11.0)
    color = tint(color, np.array([36.0, 33.0, 36.0]) + (dust * 0.65)[:, None], undertape)
    # Baby hairs continue past the irregular fringe of the undercut.
    from .scalp import line

    phi = np.arctan2(x, 6.0 - z)
    dist = line(phi) - y
    twist = (
        phi + 0.0047 * dist * np.sin(1.43 * phi - 0.8) + 0.029 * np.sin(0.061 * dist + 3.0 * phi)
    )
    lock = np.sin(31.0 * twist + 0.3) + 0.78 * np.sin(43.0 * twist - 1.0)
    whisker = np.sin(164.0 * twist) - np.sin(288.0 * twist + 0.19 * lock)
    fine_roots = dist - 2.84 * lock - 2.29 * whisker
    pull = ease((21.0 - fine_roots + 1.27 * mid) / 22.0)
    base = np.maximum(6.0, 16.0 + 2.7 * lock + 2.1 * whisker + 2.8 * fine)
    hair = base[:, None] + np.array([-0.2, 0.2, 2.4])
    color = tint(color, hair, pull * ease((y - 18.0) / 20.0))
    # Deep shade where gauze and collar meet, with two raised jersey ribs.
    # Follow the neck on the rigid piece as he leans forward to call roll.
    nape = ease((z + 62.0) / 43.0)
    horizon = -71.0 - 11.0 * ease((-z + 39.0) / 70.0) - 4.6 * np.cos(x * 0.065)
    side = ease((horizon - y) / 29.0) * nape
    shadow = 1.0 - 0.43 * ease((-y - 36.0) / 67.0) * nape
    color *= shadow[:, None]
    rib = 2.0 * np.sin(0.64 * x + 0.29 * z + np.sin(0.053 * y)) + 1.83 * np.sin(0.71 * y)
    throat = np.array([19.0, 20.0, 24.0]) + (0.43 * dust + rib)[:, None]
    color = tint(color, throat, side)
    return color * (1.0 - (0.64 - 0.17 * bell(ring, 4.7, 3.46))[:, None] * ao[:, None])


def ocular(data):
    x, y, z = data.T
    a = abs(x)
    s = np.sign(x)
    dx = x - s * 31.46
    h = y - 46.2 - 0.34 * s - 0.119 * (a - 32.0)
    dy = y - 47.13 - 0.25 * s
    r = np.hypot(dx, dy)
    u = np.arctan2(dy, dx)
    grain = np.sin(93.0 * u + 3.4 * np.sin(13.0 * u) + 1.2 * r) + 0.48 * np.cos(54.0 * u - 2.21 * r)
    chalk = 5.8 * np.cos(0.44 * dx + 0.71 * dy) * np.cos(1.12 * dx - 1.57 * dy)
    # Ash grey sclera with a thin dark limbus and a cloudy off-axis glint.
    sclera = np.array([72.0, 69.0, 70.0]) + (chalk - 49.0 * ease((r - 5.6) / 6.3))[:, None]
    iris = (
        np.array([14.0, 14.0, 17.0])
        + (
            grain * 4.9
            + 5.0 * np.sin(u * 9.0 + r)
            + 8.0 * bell(r, 3.35, 1.21)
            - 15.0 * bell(r, 5.6, 0.71)
        )[:, None]
    )
    pupil = np.array([5.0, 4.0, 6.0]) + 0.16 * iris
    color = tint(sclera, iris, ease((6.2 - r) / 0.74))
    color = tint(color, pupil, ease((3.02 - r) / 0.59))
    color = tint(color, np.array([74.0, 77.0, 80.0]), 0.076 * bell(r, 1.55, 3.6))
    shade = 1.0 - 0.47 * ease((h + 0.3) / 3.5) - 0.28 * ease((-h - 2.84) / 2.6)
    shade *= 1.0 - 0.43 * ease((abs(dx) - 7.0) / 4.5)
    color *= shade[:, None]
    shine = bell(dx, 2.1, 0.57) * bell(dy, -0.68, 0.34) + 0.23 * bell(dx, 1.5, 1.87) * bell(
        dy, -0.82, 0.58
    )
    shine += 0.34 * bell(dx, -2.74, 0.34) * bell(dy, -1.2, 0.54)
    return color + shine[:, None] * [114.0, 110.0, 109.0]


def raster(p, attr, w, h, brush):
    uv = p["TEXCOORD_0"].astype(float) * [w, h]
    t = p["indices"].astype(int)
    depth, f, b = zbuffer(uv, np.zeros(len(uv)), t, (h, w))
    pix = np.zeros((h, w, 3), float)
    for off in range(0, h, 72):
        k = slice(off, off + 72)
        valid = f[k] >= 0
        if valid.any():
            q = np.einsum("ij,ijk->ik", b[k][valid], attr[t[f[k][valid]]])
            pix[k][valid] = brush(q)
    empty = f < 0
    dist, near = distance_transform_edt(empty, return_indices=True)
    pad = empty & (dist < 8.0)
    pix[pad] = pix[tuple(near[:, pad])]
    return pix


def gauze(j, ao, rng):
    y, x = np.mgrid[:72, :1024]
    u = (x - 7.0) / 1010.0
    v = (y - 6.0) / 60.0
    phi = 2.0 * np.pi * u
    z = 2.0 * np.pi * v
    # Long warp and offset weft, broken and rejoined under tension.
    phi0 = (
        phi
        + 0.0026 * np.sin(9.0 * phi + 1.85 * z + 1.37 * j)
        + 0.0031 * np.cos(7.0 * phi + 0.74 * z)
    )
    cut = z + 0.076 * np.sin(18.0 * phi - j + 0.62 * z) + 0.208 * np.sin(4.0 * phi + j + z * 0.71)
    warp = np.cos(23.0 * cut + 0.54 * np.sin(48.0 * phi + z))
    weft = np.sin(251.0 * phi0 + 1.73 * z)
    seed = rng.standard_normal(x.shape)
    torn = gaussian_filter(seed, (0.49, 4.4)) * 4.63
    thread = gaussian_filter(seed, (0.25, 10.9)) * 5.3
    heave = gaussian_filter(seed, (3.3, 24.0)) * 31.0
    cross = warp * (1.0 + 0.27 * weft)
    cord = np.sin(4.0 * cut + 2.0 * np.cos(4.0 * phi - j))
    tone = 6.6 * cross + 3.3 * weft + 5.3 * cord + 4.26 * torn + 4.9 * seed + 3.48 * heave
    tone += 6.1 * thread + 2.7 * np.sin(5.0 * phi0 + 3.0 * z)
    margin = np.minimum(v, 1.0 - v)
    tone += bell(margin, 0.046, 0.038) * (21.0 + 6.4 * weft) - 8.9 * bell(margin, 0.12, 0.044)
    tone -= 7.0 * ease((0.009 - margin) / 0.02)
    tone += [57.0, 33.0, 37.0, 23.0][j]
    if j == 0:
        tone -= 14.0 * bell(v, 0.669 + 0.085 * np.sin(9.0 * phi), 0.063)
        tone += 12.0 * bell(v, 0.749 + 0.085 * np.sin(9.0 * phi), 0.031)
    if j == 1:
        tone -= 16.4 * ease((0.704 - v + 0.23 * np.sin(3.0 * phi)) / 0.54)
    tone += 5.2 * np.sin(19.0 * cut + 0.72 * np.sin(phi * 14.0))
    tone += 8.8 * bell(margin, 0.032, 0.026) - 5.2 * bell(margin, 0.145, 0.086)
    tone -= 15.0 * ease((v - 0.77) / 0.21) * ease((0.981 - v) / 0.05)
    tone += 1.8 * np.cos(22.0 * z + 0.9 * np.sin(phi0 * 22.0)) + 3.9 * np.cos(
        188.0 * phi0 + 0.72 * z
    )
    rgb = np.array([0.35, -0.83, 1.85]) + tone[..., None]
    return rgb * (1.0 - 0.86 * ao[..., None])


def bump(rgb, gain):
    lum = rgb.mean(2)
    fine = gaussian_filter(lum, 0.53) - gaussian_filter(lum, 2.28)
    dy, dx = np.gradient(fine)
    grad = np.stack([-dx, dy], axis=-1) * np.asarray(gain)[..., None]
    n = unit(np.dstack([grad, np.ones_like(dx)]))
    return 127.5 * (1.0 + n)


def encode(a, src, pix):
    original = a.g.image_bytes(src)
    img = Image.open(BytesIO(original))
    atlas = Image.fromarray(np.clip(np.rint(pix), 0.0, 255.0).astype(np.uint8))
    atlas.format, atlas.layer, atlas.quantization = img.format, img.layer, img.quantization
    for quality in ["keep", *range(96, 66, -1)]:
        out = BytesIO()
        atlas.save(
            out, "JPEG", quality=quality, optimize=True, progressive=True, subsampling="keep"
        )
        if out.tell() <= len(original):
            a.changes[a.doc["images"][src]["bufferView"]] = out.getvalue()
            return
    raise ValueError("image exceeds original budget")


def paint(a, ao, skin):
    p = a.parts[8]
    ring = np.zeros(len(ao))
    # chart.head emits the mouth chart last, in the original loop order.
    ring[skin - 1233 : skin - 1] = np.repeat(np.arange(1, 23), 56)
    ring[skin - 1] = 23.0
    data = np.column_stack(
        [p["POSITION"].astype(float) * 1000.0, p["NORMAL"], ao, ring, np.arange(len(ao)) < skin]
    )
    photo = np.array(Image.open(BytesIO(a.g.image_bytes(0)))).astype(float)

    def brush(attr):
        rgb = np.repeat(attr[:, 6:7], 3, axis=1)
        active = attr[:, 8] > 0.5
        if active.any():
            rgb[active] = face(attr[active, :8], photo)
        return rgb

    rgb = raster(p, data, 1024, 1024, brush)
    rng = np.random.default_rng(6096)
    for j in range(4):
        k = slice(734 + 72 * j, 806 + 72 * j)
        rgb[k] = gauze(j, rgb[k, :, 0], rng)
    for j in range(2):
        k = slice(544 + j * 93, 592 + j * 93)
        u, v = np.mgrid[-24:24, :184]
        fiber = np.sin(1.14 * u + 0.62 * np.sin(v * 0.27) + v * 0.048)
        noise = rng.standard_normal(u.shape)
        pulls = gaussian_filter(noise, (0.38, 4.5))
        body = 47.7 + 12.0 * fiber + 26.0 * pulls + 8.0 * noise + 6.0 * np.sin(0.113 * v + 0.21 * u)
        body += 11.0 * bell(abs(u), 14.0, 4.0) - 8.0 * bell(abs(u), 9.0, 3.0)
        color = np.array([1.0, -0.27, 1.46]) + body[..., None]
        rgb[k, :184] = color * (1.0 - 0.67 * rgb[k, :184, :1])
    rgb[-2:] = rgb[-3]
    strength = np.full(rgb.shape[:2], 0.022)
    strength[734:] = 0.032
    strength[534:700, :184] = 0.020
    encode(a, 0, rgb)
    encode(a, 1, bump(rgb, strength))
    p = a.parts[9]
    pix = raster(p, p["POSITION"].astype(float) * 1000.0, 768, 1024, ocular)
    enamel(a, pix)
    encode(a, 2, pix)


def enamel(a, pix):
    # The two columns beside the ocular domes are free. Pack a row
    # for each crown here so no texture resource or material is added.
    p = a.parts[11]
    metal = a.doc["materials"][a.specs[11]["material"]]["pbrMetallicRoughness"]
    metal.update(
        baseColorFactor=[1.0, 1.0, 1.0, 1.0], baseColorTexture={"index": 2}, roughnessFactor=0.56
    )
    edge = a.doc["materials"][a.specs[12]["material"]]["pbrMetallicRoughness"]
    edge["baseColorFactor"] = [0.173, 0.161, 0.176, 1.0]
    v = p["POSITION"].astype(float) * 1000.0
    uv = p["TEXCOORD_0"].reshape(12, 42, 2)
    y, x = np.mgrid[:160, :132]
    u = (x - 65.5) / 56.0
    t = (y - 10.0) / 139.0
    for i, pts in enumerate(v.reshape(12, 42, 3)):
        x0 = 9 if i < 6 else 627
        y0 = 12 + 167 * (i % 6)
        sign = 1.0 if i < 6 else -1.0
        a0 = pts[:, 0]
        b = sign * (pts[:, 1] + 0.132 * a0)
        uv[i, :, 0] = (x0 + 9.5 + 112.0 * (a0 - a0.min()) / np.ptp(a0)) / 768.0
        uv[i, :, 1] = (y0 + 10.0 + 139.0 * (b - b.min()) / np.ptp(b)) / 1024.0
        val = [41.0, 52.0, 56.0, 49.0, 45.0, 40.0, 46.0, 54.0, 57.0, 53.0, 51.0, 46.0][i]
        light = 0.93 - 0.27 * u * u - 0.46 * ease((t - 0.28) / 0.61)
        bright = 12.0 * bell(u, 0.07, 0.55) * bell(t, 0.31, 0.23) + 8.0 * bell(t, 0.17, 0.072)
        n = np.sin(u * 33.0 + i * 0.66 + t * 0.87) + np.sin(16.0 * u + 34.0 * t + i)
        ink = (val * light + bright + 1.74 * n)[..., None] + np.array([6.0, 0.6, -1.0])
        stain = ease((t - 0.48) / 0.26) + 0.2 * bell(u, -0.84, 0.26)
        ink *= 0.78 + 0.2 * bell(i % 6, 1.5, 1.05)
        ink += stain[..., None] * [5.0, -3.0, -3.0]
        pix[y0 : y0 + 160, x0 : x0 + 132] = ink
