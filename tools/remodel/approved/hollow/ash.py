"""Carbonised epidermis with a fine underlayer and a cracked wet outer layer."""

from io import BytesIO

import numpy as np
from PIL import Image
from pupils.shape import bell, ease
from pupils.tone import mottle
from wraith.ink import bump, encode, raster, sample, tint

from .craquelure import relief, trace
from .expression import canthus
from .glaze import material
from .grimace import center


def sockets(x, y, z, fine):
    d = abs(x) - 32.0
    h = y - canthus(x)
    arc = h + 4.46 - 0.016 * d * d
    puce = bell(h, -3.1, 12.5) * bell(d, -0.67, 17.6)
    recess = bell(h, 0.0, 8.6) * bell(d, 0.41, 16.2)
    lid = bell(arc, 0.53, 0.61) * bell(d, 0.0, 9.7)
    fold = bell(arc, -1.48, 0.77) + 0.69 * bell(arc, -5.3, 0.71)
    rim = bell(arc, -2.78, 0.84) + 0.58 * bell(arc, -6.53, 1.04)
    cracks = bell(d, 15.0, 5.29) * (bell(h, 0.31 * d - 3.0, 0.71) + bell(h, 1.0 - 0.27 * d, 0.59))
    color = (
        np.array([65.0, 60.0, 63.0])
        + (5.0 * fine + lid * 26.0 - fold * 17.0 + rim * 11.0 - cracks * 14.0)[:, None]
    )
    color *= ((1.0 - 0.71 * puce) * (1.0 - 0.78 * recess))[:, None]
    color += lid[:, None] * [16.0, 11.0, 9.0]
    mask = bell(h, 0.0, 18.36) * ease((28.0 - abs(d)) / 11.0)
    return np.maximum(color, 1.0), mask * ease((-z - 42.0) / 28.0)


def mouth(color, x, y, z, fine, mid, ring):
    h = y - center(x)
    # Emboss the vermilion and paint the part hidden behind the teeth a
    # much darker colour. The same edge is visible during the white phase.
    grain = np.sin(0.86 * x + 0.27 * y + 0.63 * mid) + np.sin(1.89 * x - 0.54 * y)
    lip = np.array([42.0, 29.0, 30.0]) + (5.7 * fine + 3.46 * mid + 2.81 * grain)[:, None]
    ridge = bell(ring, 6.28, 0.78) * (0.58 + 0.31 * fine + 0.12 * grain)
    lip += ridge[:, None] * [23.0, 22.0, 27.0]
    lift = bell(ring, 9.0, 1.46) * ease((-h + 1.0) / 6.0)
    lip += lift[:, None] * [44.0, 23.0, 16.0]
    upper = bell(ring, 8.0, 1.83) * ease((h + 1.0) / 4.0)
    lip -= upper[:, None] * [16.0, 14.0, 13.0]
    bronzed = bell(ring, 10.51, 1.65) * bell(abs(x), 29.0, 4.11) * ease((0.27 - h) / 2.6)
    lip += bronzed[:, None] * [88.0, 42.0, 8.0]
    edge = bell(ring, 6.83, 1.13) * ease((fine - 0.09) / 1.21)
    lip += edge[:, None] * [26.0, 30.0, 36.0]
    corner = ease((abs(x) - 21.0) / 8.0) * ease((ring - 2.0) / 3.0) * ease((11.8 - ring) / 2.18)
    lip *= 1.0 - 0.42 * corner[:, None]
    out = tint(color, lip, ease((ring - 2.41) / 2.74))
    inner = np.array([8.0, 4.0, 6.0]) + (1.38 * fine + 0.76 * mid)[:, None]
    return tint(out, inner, ease((ring - 9.0) / 4.7))


def ash(data, pic, maps):
    x, y, z, nx, ny, nz, ao, ring = data.T
    a = abs(x)
    front = ease((-z - 39.0) / 21.0)
    fine, mid, large = mottle(x, y, z)
    # Retain stippling from the original skin between the nose and temple.
    # Avoid projecting any of its hair, pupils or painted smile.
    s = sample(pic, 384.0 - 2.91 * x, 586.0 - 3.12 * y)
    grain = np.clip(s.mean(1) - 29.0, -17.0, 27.0)
    grain *= (
        ease((y - 1.0) / 9.0)
        * ease((36.0 - y) / 11.0)
        * ease((a - 15.0) / 11.0)
        * ease((62.0 - a) / 12.0)
        * front
    )
    dust = 5.41 * fine + 2.14 * mid + 1.81 * large + grain * 0.31
    base = np.array([57.0, 56.0, 59.0]) + (dust + 3.91 * np.clip(-nz, 0.0, 1.0))[:, None]
    warm = bell(a, 16.0, 18.0) * bell(y, 6.0, 19.0) * front
    base += warm[:, None] * [6.0, 2.0, 1.0]
    base *= (1.0 - 0.24 * bell(a, 8.0, 12.0) * bell(y, 39.0, 17.0) * front)[:, None]
    base += bell(y, 22.0, 11.0)[:, None] * front[:, None] * [4.0, 4.0, 6.0]
    lid, weight = sockets(x, y, z, fine)
    base = tint(base, lid, weight)
    delta = y - canthus(x)
    lower = bell(delta, -7.92 + 0.018 * (a - 32.0) ** 2, 0.74) - bell(
        delta, -6.48 + 0.018 * (a - 32.0) ** 2, 0.91
    )
    base -= (lower * 13.1 * bell(a, 32.0, 13.0) * front)[:, None]
    # A ragged frown and interruption at the inner brow.
    axis = y - 57.0 - 0.27 * (a - 22.0) + 0.016 * (a - 29.0) ** 2 + 0.42 * mid
    w = ease((50.0 - a) / 11.0) * ease((a - 9.0) / 7.0) * front
    brow = bell(axis, 1.0, 3.94)
    hairs = np.sin(3.42 * y - 0.65 * x + 1.86 * mid + np.sin(0.297 * x - 0.714 * y))
    base -= (w * brow * (34.0 - 6.57 * hairs))[:, None]
    crease = bell(a, 4.75 + 0.193 * (y - 56.0), 1.1) - 0.62 * bell(a, 7.2 + 0.24 * (y - 56.0), 1.69)
    base -= (crease * 23.3 * bell(y, 63.0, 12.0) * front)[:, None]
    nostril = bell(a, 9.76, 4.7) * bell(y, 0.14 - 0.117 * (a - 10.0), 3.13) * front
    wing = bell(a, 17.81 + 0.32 * (y - 1.0), 2.1) * bell(y, 3.0, 7.0) * front
    base *= ((1.0 - 0.93 * nostril) * (1.0 - 0.38 * wing))[:, None]
    base += (bell(a, 5.7, 5.0) * bell(y, 8.0, 3.3) * front)[:, None] * [19.0, 18.0, 18.0]
    split = y + 0.95 * (a - 21.0) + 1.23 + 0.19 * x
    cheek = front * ease((a - 18.0) / 6.0) * ease((43.0 - a) / 8.0)
    base += (cheek * (-14.0 * bell(split, 0.0, 1.81) + 8.0 * bell(split, 2.86, 2.6)))[:, None]
    ear = ease((a - 62.0) / 14.0) * ease((z + 31.0) / 21.0) * ease((33.0 - z) / 19.0)
    hollow = bell(y, 32.0, 9.2) * bell(z, 1.0, 8.2)
    rim = bell(y, 44.0, 11.0) * bell(z, 11.2 - 0.027 * (y - 42.0) ** 2, 3.69)
    auricle = np.array([63.0, 54.0, 55.0]) + (dust - 24.0 * hollow + 14.0 * rim)[:, None]
    base = tint(base, auricle, ear)
    trench, bank = trace(maps, x, y, z, ring)
    base *= (1.0 - 0.98 * np.minimum(1.0, trench))[:, None]
    base += (bank * (29.43 + 6.11 * fine))[:, None]
    cap = 1.0 - 0.68 * ease((y - 87.0) / 49.0) * ease((z + 95.0) / 47.0)
    # Shade the roots and the short nap towards the back of the skull.
    # The neck stays dark even when the exposed face turns white.
    from .fringe import hairline

    phi = np.arctan2(x, 6.0 - z)
    fall = hairline(phi) + 3.61 * fine + 3.86 * mid
    nap = ease((y - fall + 21.0) / 24.0) * ease((z + 128.0) / 19.0)
    cap *= 1.0 - 0.71 * nap
    height = -52.0 + 55.0 * ease((z + 70.0) / 104.0)
    neck = ease((height - y) / 39.0)
    # Beneath the jaw a small V of lighter tendon meets the collar.
    # Keep the charcoal mottling through the throat when the face turns.
    line = z + 5.0 - 0.49 * (y + 57.0) + 0.84 * mid
    tension = bell(line, -4.2, 5.73) - 0.83 * bell(line, 3.9, 4.23)
    cord = bell(z, -31.0, 18.0) * (bell(a, 21.0, 4.1) - 0.81 * bell(a, 14.0, 3.47))
    grain = neck * (8.7 * tension + 7.1 * cord + 2.46 * np.sin(y * 0.442 + 0.232 * x + mid))
    base += grain[:, None] * [1.14, 1.0, 0.92]
    cap *= 1.0 - (0.31 + 0.36 * ease((-y - 81.0) / 43.0)) * neck
    # Damp ridges on the bridge, wet pores above the brow and the
    # underside of the cheek. Tilt the specular break across a fault.
    nose = bell(x, 3.71, 4.86) * bell(y, 7.63, 2.41)
    bridge = bell(x, 4.8, 3.14) * bell(y, 21.0, 16.71)
    glabella = bell(y, 71.0 + 0.18 * x, 14.0) * bell(x, 24.0, 24.0)
    ridge = bell(a, 47.0, 10.71) * bell(y, 16.0, 14.0)
    wet = 0.14 + ease((fine + 0.13) / 1.34) * (0.76 + 0.39 * mid)
    gleam = wet * (42.0 * nose + 15.61 * bridge + 16.32 * glabella + 7.87 * ridge)
    base += (front * gleam)[:, None] * [0.81, 0.92, 1.1]
    base *= cap[:, None]
    base = mouth(base, x, y, z, fine, mid, ring)
    return np.maximum(2.0, base * np.maximum(0.25, 1.0 - 1.16 * ao[:, None]))


def paint(a, ao, ring):
    p = a.parts[5]
    data = np.column_stack([p["POSITION"].astype(float) * 1000.0, p["NORMAL"], ao, ring])
    pic = np.array(Image.open(BytesIO(a.g.image_bytes(0)))).astype(float)
    maps = relief()
    pix = raster(p, data, 1024, 1024, lambda d: ash(d, pic, maps))
    encode(a, 0, pix)
    gain = np.full((1024, 1024), 0.04)
    gain[769:] = 0.024
    encode(a, 1, bump(pix, gain))
    material(a, 5)["roughnessFactor"] = 0.635
