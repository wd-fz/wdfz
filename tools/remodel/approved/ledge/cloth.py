"""Dust dragged across the black jacket by contact with old masonry."""

import numpy as np
from echo.cloth import seam
from hollow.glaze import material
from pupils.shape import bell, ease
from pupils.tone import mottle
from wraith import ink


def tape(x, y, z, k, u):
    a = abs(x)
    # The sleeve seam is on the inside of the arm. On the crown of the
    # sleeve the distance across the twin strips is measured in space;
    # past the first folds it is measured around the ring instead.
    top = -6.49 + np.sign(x) * 2.29
    across = (u - np.where(k == 1.0, 1334.5, 1806.5)) * 0.706
    bend = ease((y - 1341.0) / 109.0) * ease((84.0 - abs(across)) / 36.0)
    d = np.where(k == 0.0, z - top, across + (z - top - across) * bend)
    d += 1.67 * np.sin(0.019 * y + 0.71 * np.sign(x))
    a0 = abs(d)
    gate = np.where(k == 0.0, ease((a - 79.0) / 22.0) * ease((y - 1343.0) / 54.0), 1.0)
    band = ease((a0 - 2.93) / 1.17) * ease((18.8 - a0) / 1.43)
    groove = bell(a0, 4.89, 0.62) + bell(a0, 16.9, 0.79)
    border = bell(a0, 19.68, 0.87) + bell(a0, 2.24, 0.83)
    return band * gate, gate * ((5.2 + 4.11 * np.cos(y * 1.37)) * groove - 10.9 * border)


def chalk(x, y, z, k, noise):
    fine, grain, patch = noise
    front = ease((-z - 12.0) / 63.0)
    # Irregular vertical tracks from the raked concrete. Keep the
    # shoulder and the seat much cleaner than the left pocket.
    sleeve = k != 0.0
    chest = bell(x, 71.0, 58.0) * bell(y, 1241.0, 63.0)
    pocket = bell(x, -87.0, 41.0) * bell(y, 1115.0, 55.0)
    lower = bell(x, 107.0, 42.0) * bell(y, 1024.0, 38.0)
    back = bell(x, 93.0, 45.0) * bell(y, 1225.0, 97.0) + 0.66 * bell(x, -66.0, 44.0) * bell(
        y, 1003.0, 53.0
    )
    pressure = (
        front * (0.81 * chest + 1.21 * pocket + 0.51 * lower) + ease((z - 21.0) / 58.0) * back
    )
    pressure = np.where(
        sleeve, 0.67 * bell(y, 1179.0, 61.0) + 0.24 * bell(y, 988.0, 43.0), pressure
    )
    drift = 0.056 * y + 2.44 * grain + 1.17 * patch
    w = x + 0.11 * y + 0.26 * z + 1.31 * np.sin(0.087 * y) + 0.47 * patch
    line = (
        np.cos(0.74 * w)
        + 0.73 * np.cos(1.13 * w + 0.035 * drift)
        + 0.61 * np.cos(0.267 * w + 0.21 * drift)
    )
    scuff = ease((0.41 * fine + 0.63 * grain + 0.54 * patch + 0.71 * line - 0.19) / 2.24)
    return pressure * (4.96 + 46.21 * scuff + 4.18 * grain + 1.71 * patch)


def jacket(data, noise):
    x, y, z, _nx, _ny, _nz, _ao, depth, edge, k, u, v = data.T
    fine, grain, patch = noise
    front = ease((-z - 32.0) / 54.0)
    body = k == 0.0
    hem = np.where(body, 956.3 - 9.91 * ease((z + 15.0) / 79.0), 953.6 + 0.61 * np.sign(x))
    h = y - hem + 3.43 * np.sin(x * 0.069 + z * 0.053) + 0.27 * grain
    rib = ease((3.1 - h) / 4.7)
    belt, thread = tape(x, y, z, k, u)
    light = ink.tint(np.array([20.6, 24.4, 31.4]), np.array([91.6, 95.7, 99.1]), belt)
    trim = seam(h, u) * 0.61 + thread
    yarn = (
        3.41 * np.cos(1.45 * u + 0.37 * grain) + 2.31 * np.sin(0.94 * u) + 1.72 * np.cos(0.17 * v)
    )
    light = ink.tint(light, np.array([24.3, 25.8, 30.3]) + yarn[:, None], rib)
    # Pinched cloth underneath the zipper and bag at either side.
    top = front * body * ease((1409.0 - y) / 35.0)
    trim += top * (0.52 * seam(abs(x - 1.5) - 10.1, y) - 11.3 * bell(x, 1.4, 10.4))
    slit = abs(x) + 0.135 * (y - 1202.0) - 109.8 - 1.42 * np.sin((1202.0 - y) * 0.036 + np.sign(x))
    pocket = body * front * ease((y - 1003.0) / 23.0) * ease((1220.0 - y) / 23.0)
    trim += pocket * (0.63 * seam(slit + 10.6, y) - 20.6 * bell(slit, 4.0, 7.1))
    shoulder = bell(abs(x), 155.0, 22.0) * body
    trim += shoulder * 0.66 * seam(y + np.square(z) * 0.0039 - 1464.0, z)
    dye = chalk(x, y, z, k, noise)
    wear = edge * (24.8 + 7.3 * grain + 6.82 * fine) + 8.5 * depth
    light += (trim + dye + wear)[:, None]
    inner = np.array([97.0, 79.0, 72.0]) + (4.6 * patch + 3.27 * fine)[:, None]
    return ink.tint(light, inner, ease((depth - 0.29) / 0.61))


def pants(data, noise):
    x, y, z, _nx, _ny, _nz, _ao, _depth, _edge, _k, u, _v = data.T
    fine, grain, patch = noise
    outward = ease((abs(x) - 133.0) / 25.0)
    side = outward * seam(z - 8.21 + 0.016 * (y - 328.0), y) * 0.63
    buckled = y - 92.1 + 7.2 * np.sin(0.057 * x + 0.016 * z)
    leg = 0.62 * seam(buckled, u)
    knee = bell(y, 476.0, 88.0) * ease((-z - 13.0) / 51.0)
    cuff = bell(y, 127.0, 42.0)
    fade = knee * (6.11 + 1.49 * patch) + cuff * (4.8 + 2.21 * grain)
    rubbed = ease((0.49 * grain + 0.63 * patch + 0.31 * fine - 0.65) / 1.73)
    dye = fade * (1.0 + 0.42 * rubbed) + 0.36 * bell(y, 701.0, 118.0) * rubbed * 17.4
    return np.array([19.3, 22.3, 26.8]) + (leg + side + dye)[:, None]


def binding(data, noise):
    x, y, z, nx, _ny, nz, _ao, _depth, _edge, k, u, v = data.T
    fine, grain, patch = noise
    # Grey cotton undershirt and inner neck rib.
    inside = ease((-nx * x - nz * (z + 16.0) - 13.0) / 39.0) * (k == 4.0)
    c = np.array([92.0, 89.0, 86.0]) + (4.11 * np.cos(u * 1.26) - 11.0 * (k == 4.0))[:, None]
    c *= 1.0 - 0.63 * inside[:, None]
    c *= 1.0 - 0.59 * ((k == 4.0) * ease((z + 97.0) / 43.0) * ease((829.0 - v) / 20.0))[:, None]
    # Slider and folded teeth set into the two leaves of the collar.
    closed = k == 7.0
    lapel = (k == 8.0) | (k == 9.0)
    d = np.where(closed, abs(u - 1676.0), u - np.where(k == 8.0, 1702.0, 1776.0))
    height = np.where(closed, 1.0, ease((1010.0 - v) / 79.0))
    teeth = ease((5.6 - d) / 1.51) * ease((d + 1.96) / 1.91) * height
    serration = np.cos(v * np.where(closed, 2.92, 2.44) + np.sign(u - 1676.0) * 1.36)
    thread = seam(d - 9.42, v) * 0.68 + 3.41 * np.cos(1.41 * d)
    thread += lapel * (seam(d - 56.1, v) * 0.81 - 16.0 * ease((-d + 0.4) / 6.0))
    scuff = lapel * ease((grain + 0.71 * patch + 0.41 * fine - 1.12) / 1.97) * 17.9
    fabric = np.array([23.0, 27.0, 34.0]) + (thread + scuff)[:, None]
    pin = (
        np.array([94.0, 90.0, 86.0])
        + (29.0 * serration + 9.0 * grain - 39.0 * bell(d, 0.0, 1.41))[:, None]
    )
    c[closed | lapel] = ink.tint(fabric, pin, teeth)[closed | lapel]
    c[k == 10.0] = [9.0, 9.0, 10.0]
    metal = (k == 11.0) | (k == 12.0)
    c[metal] = [109.0, 101.0, 92.0] + (14.1 * fine + 11.2 * patch + 17.63 * np.cos(0.28 * v))[
        metal, None
    ]
    # Raised, turned pocket openings with an inset line of stitching.
    bag = k >= 13.0
    s = (u - 1873.0) / 168.0
    piping = (
        0.72 * seam(s * 24.0 - 3.0, y)
        + 0.62 * seam(s * 22.0 - 18.0, y)
        - 16.0 * bell(s, 0.32, 0.142)
    )
    piping += bell(x, -115.0, 16.0) * bell(y, 1115.0, 45.0) * (11.39 + 6.13 * patch)
    c[bag] = [25.8, 29.1, 34.4] + piping[bag, None]
    return c


def weather(data):
    x, y, z, _nx, _ny, _nz, ao, _depth, _edge, k, u, v = data.T
    k[:] = k.round()
    noise = mottle(x, y, z)
    fine, grain, patch = noise
    rgb = np.empty((len(x), 3))
    legs = (k == 5.0) | (k == 6.0)
    for mask, brush in ((k < 3.0, jacket), (legs, pants), ((k > 2.0) & ~legs, binding)):
        if np.any(mask):
            rgb[mask] = brush(data[mask], tuple(n[mask] for n in noise))
    grainline = np.cos(1.72 * u + 0.41 * grain) * np.sin(1.27 * v) + 0.38 * np.cos(1.23 * u)
    fold = 1.41 * np.sin(0.057 * y + 0.037 * x) + 1.6 * np.cos(0.039 * z - 0.047 * y)
    light = ease((rgb.mean(1) - 59.0) / 37.0)
    dust = 2.57 * fine + 1.86 * grain + 1.48 * patch + 0.68 * fold + 1.36 * grainline
    spot = ease((patch + 0.46 * grain + 0.31 * fine + 0.22 * fold - 1.86) / 1.24)
    weathering = dust + spot * (7.51 - 29.4 * light)
    gain = np.where(legs, 0.53, 1.0) * np.where(k > 6.0, 0.76, 1.0)
    rgb += (weathering * gain)[:, None]
    return np.maximum(2.0, rgb * np.clip(1.0 - 1.07 * ao, 0.28, 1.0)[:, None])


def bake(a, labels, ao):
    p = a.parts[1]
    data = np.c_[
        p["POSITION"].astype(float) * 1000.0,
        p["NORMAL"],
        ao,
        labels,
        p["TEXCOORD_0"] * [2048.0, 1024.0],
    ]
    rgb = ink.raster(p, data, 2048, 1024, weather)
    ink.encode(a, 4, rgb)
    gain = np.full((1024, 2048), 0.022)
    gain[864:, 1650:] = 0.013
    ink.encode(a, 5, ink.bump(rgb, gain))
    material(a, 1)["roughnessFactor"] = 0.783
