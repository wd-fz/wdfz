"""Rebake the X08 cheek, mouth, clouded iris and damaged cloth."""

from io import BytesIO

import numpy as np
from echo import gaze
from hollow.glaze import crowns, material
from PIL import Image
from pupils.shape import bell, ease
from scipy.ndimage import gaussian_filter
from tutor import flakes
from wraith.ink import bump, encode, raster, sample, tint


def line(x, role):
    if role == "offset":
        return -38.5 - 0.029 * x - 0.0014 * x * x
    return -37.69 - 0.177 * x + 0.00348 * x * x


def skin(p, role, src, grain):
    x, y, z, nx, ny, nz, ao, r, shade = p.T
    a = abs(x)
    # Reuse only the unoccluded cheek, nose and forehead pigment. The
    # occlusion, mouth interior, perimeter of the face and neck follow
    # the new volume, so baked eyes and hair cannot show in profile.
    u = 384.0 - x * (3.56 + 0.18 * bell(y, -21.0, 25.0))
    h = 561.7 - 3.115 * y
    if role == "offset":
        h += 4.41 + 0.091 * y
    pix = sample(src, u, h)
    pores = sample(
        grain,
        np.mod(378.0 - x * 4.1 + z * 1.7, 840.0) + 87.0,
        np.mod(506.0 - y * 3.8 + z * 1.542, 726.0) + 146.0,
    )
    texture = (
        0.47 * pores + np.sin(x * 0.36 + y * 0.21 + np.sin(y * 0.7) + z * 0.29)[:, None] * 1.67
    )
    face = ease((-z - 16.0) / 36.0)
    neck = ease((-y - 48.0) / 48.0) * ease((z + 81.0) / 39.0)
    fall = ease((79.0 - y) / 34.0) * ease((69.0 - a) / 19.0)
    color = np.array([88.0, 84.0, 83.0]) + texture
    color *= (1.0 - 0.16 * neck - 0.35 * ease((y - 69.0) / 49.0))[:, None]
    mask = (
        face
        * ease((y + 86.0) / 22.0)
        * (0.62 + 0.38 * fall)
        * ease((75.0 - a) / 18.0)
        * ease((130.0 - y) / 37.0)
    )
    # A narrow shadow covers the eye socket independently of the cornea.
    dy = y - 37.41 - 0.09 * (a - 31.0)
    orbit = bell(dy, -1.0, 13.6) * bell(a, 31.4, 16.4) * face
    orbit2 = ease((13.0 - abs(dy)) / 7.0) * ease((19.7 - abs(a - 31.0)) / 7.1) * face
    mask *= 1.0 - 0.87 * orbit2
    # Suppress the baked side of the old jaw, especially below the cheek.
    limit = 62.71 - 0.215 * np.maximum(0.0, -y - 6.0) - 0.0073 * np.maximum(-y - 16.0, 0.0) ** 2
    mask *= ease((np.maximum(24.0, limit) - a) / 13.0) * ease((-z - 48.0) / 18.0)
    color = tint(color, pix * 1.067, mask)
    color *= 1.0 - 0.48 * orbit[:, None]
    color += texture * 0.89
    ala = face * bell(a, 11.56, 4.9) * bell(y, -5.3, 3.66)
    color *= 1.0 - 0.246 * ala[:, None]
    if role != "mouthless":
        lips = ease((r - 2.0) / 3.0) * ease((12.0 - r) / 4.0)
        split = ease((r - 8.4) / 3.2)
        blood = bell(y, line(x, role), 6.62) * face * ease((39.0 - a) / 11.0)
        lip = (
            np.array([56.0, 45.0, 43.0])
            + 1.14 * texture
            + np.cos(3.56 * x + 0.83 * y)[:, None] * 1.21
        )
        color = tint(color, lip, np.maximum(0.78 * lips, 0.32 * blood))
        color = tint(color, texture * 0.24 + [13.0, 7.0, 9.0], split)
        color *= 1.0 - 0.39 * bell(a, 28.0, 5.51)[:, None] * blood[:, None]
    exposure = 1.0 - 0.54 * ao - 0.31 * shade
    exposure *= 1.0 - 0.14 * neck - 0.28 * bell(y, -118.0, 23.4) * neck
    return color * np.maximum(0.13, exposure[:, None])


def paint(a, d):
    name = a.role
    src = np.asarray(Image.open(BytesIO(a.g.image_bytes(0))), float)
    grain = src - gaussian_filter(src, (3.1, 3.1, 0.0))
    v = np.c_[d["v"], d["n"], d["ao"], d["ring"], d["shade"]]
    pix = raster(a.parts[0], v, 1024, 1024, lambda q: skin(q, name, src, grain))
    encode(a, 0, pix)
    encode(a, 1, bump(pix, 0.026))
    material(a, 0).update(roughnessFactor=0.827, metallicFactor=0.135)

    def look(p):
        x, y, z = p.T
        side = np.sign(x)
        cx = 32.16 * side
        cy = 37.16 - 0.31 * side
        if name == "wide":
            cy += -0.6 + 0.74 * side
        elif name == "offset":
            cx -= 0.84
            cy += 1.14 - 1.8 * side
        v = p.copy()
        v[:, 0] = 31.48 * side + (x - cx) * 0.915 - 0.43 * side
        v[:, 1] = 37.42 + (y - cy) * 0.936 + 0.36 * side
        rgb = gaze.cornea(v, 0.0, 37.42)
        rr = np.hypot(x - cx, y - cy)
        if name == "offset":
            # A cloudy iris on the subject's left. Keep a dark limbus
            # so the change survives the dark adaptation in the game.
            cloud = np.array([103.0, 86.0, 55.0]) + bell(rr, 2.74, 1.27)[:, None] * [
                24.0,
                23.0,
                18.0,
            ]
            cloud += bell(rr, 0.17, 2.13)[:, None] * [12.0, 23.0, 48.0]
            rgb = tint(rgb, cloud, ease((6.2 - rr) / 1.37) * (x < 0.0))
        return rgb * (1.0 - 0.19 * ease((rr - 3.0) / 9.0))[:, None] + (
            bell(x - cx, 1.71, 0.54) * bell(y - cy, 1.29, 0.43)
        )[:, None] * [69.0, 74.0, 78.0]

    pix = np.zeros((1024, 768, 3))
    for i in (5, 6):
        part = a.parts[i]
        points = (
            part["POSITION"].astype(float) * 1000
            + np.array(a.doc["nodes"][i]["translation"]) * 1000.0
        )
        pix += raster(part, points, 768, 1024, look)
        material(a, i).update(roughnessFactor=0.59, metallicFactor=0.32)
    flakes.powder(pix)
    if name != "mouthless":
        crowns(a.parts[7], pix, lambda x: line(x, name), True)
        pix[:, :145] *= 0.74 if name == "wide" else 0.22
        pix[:, 624:] *= 0.52 if name == "wide" else 0.16
    encode(a, 2, pix)
    for j in [1] + ([7] if name != "mouthless" else []):
        material(a, j).update(
            baseColorTexture={"index": 2},
            baseColorFactor=[1.0, 1.0, 1.0, 1.0],
            roughnessFactor=0.87,
        )


def thread(points):
    x, y, z, row, lapel, tip = points.T
    a = abs(x)
    front = ease((18.0 - z) / 37.0)
    stripe = bell(lapel, 2.04, 0.96) * front
    warp = 1.81 * np.sin(x * 0.17 + z * 0.132 + y * 0.032) + 1.84 * np.cos(
        z * 0.463 + x * 0.793 + y * 0.116
    )
    wave = 5.4 * np.sin(x * 0.065 + z * 0.134 + np.sin(0.275 * y))
    hole = 18.0 * bell(x, 68.0, 12.0) * bell(y, -161.0, 11.0)
    blue = np.array([29.0, 31.0, 35.0]) + (0.74 * wave + warp)[:, None]
    blue += (front * ease((lapel + 4.0) / 12.0) * ease((73.0 - lapel) / 18.0))[:, None] * [
        8.0,
        9.0,
        11.0,
    ]
    blue += (stripe * 33.0 + hole)[:, None]
    neck = ease((8.36 - row) / 0.8)
    chest = front * ease((54.0 - a + 0.25 * (y + 150.0)) / 2.4)
    white = np.array([119.0, 113.0, 105.0]) + (warp * 1.72 + wave * 1.81)[:, None]
    white *= (0.62 + 0.38 * ease(row / 4.0))[:, None]
    blue = tint(blue, white, np.maximum(neck, chest))
    knot = front * ease((row - 5.4) / 1.49) * ease((14.8 - a + bell(y, -158.0, 11.0) * 5.7) / 2.5)
    tie = (
        np.array([26.0, 30.0, 33.0])
        + (0.49 * wave + warp + 9.0 * bell(np.mod(y + 0.49 * x, 18.0), 11.0, 2.0))[:, None]
    )
    blue = tint(blue, tie, knot)
    crease = bell(row, 7.98, 0.414) + bell(row, 3.02, 0.31)
    blue *= 1.0 - (0.31 * crease + 0.31 * bell(row, 1.0, 1.34))[:, None]
    blue = tint(
        blue,
        white * (0.96 - 0.22 * tip + 0.09 * bell(row, 1.14, 0.13))[:, None],
        (lapel < -180.0).astype(float),
    )
    return blue


def fabric(a, data):
    pix = raster(a.parts[-1], data, 512, 512, thread)
    y, x = np.mgrid[:512, :512]
    noise = np.random.default_rng(8641).normal(size=x.shape)
    weft = np.sin(x * 2.617 - 0.73 * y) * np.cos(y * 1.3 + x * 0.79)
    moss = gaussian_filter(noise, 1.69) * 18.0 + gaussian_filter(noise, 6.1) * 53.0
    pix += (5.0 * noise + weft * 4.0 + moss)[:, :, None]
    encode(a, 4, pix)
    encode(a, 5, bump(pix, 0.026))
