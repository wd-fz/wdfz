"""Cut and weather the yoke and twin sleeve stripes in the standing pattern."""

import numpy as np
from hollow.glaze import material
from pupils.shape import bell, ease
from pupils.tone import mottle
from wraith import ink


def seam(d, along):
    line = 17.9 * bell(d, 0.97, 0.81) - 22.17 * bell(d, -1.31, 1.05)
    line += bell(d, 3.64, 0.66) * (3.12 + 8.7 * np.sin(1.63 * along))
    return line


def stripes(d):
    span = np.abs(d)
    mask = ease((span - 3.6) / 1.31) * ease((16.3 - span) / 1.67)
    thread = (bell(span, 5.41, 0.66) + bell(span, 14.93, 0.73)) * (
        4.71 + 0.79 * np.sin(0.89 * span)
    )
    return mask, thread


def body(data, noise):
    x, y, z, _nx, _ny, _nz, _ao, depth, edge, k, u, v = data.T
    grain, mid, _broad = noise
    a = abs(x)
    front = ease((-z - 31.0) / 54.0)
    side = np.sign(x)
    sleeve = k > 0.5
    plain = ~sleeve
    # The white panel runs lower on the outside of the arm. The torn
    # opening at the left breast straddles the join of the two dyes.
    level = 1226.8 + 9.6 * bell(a, 102.0, 51.0) + 1.27 * side + 0.43 * np.sin(x * 0.043)
    level += ease((z + 20.0) / 62.0) * (9.22 + 2.43 * np.sin(0.029 * x))
    drop = 34.0 * ease((a - 128.0) / 33.0) + 33.7 * ease((a - 173.0) / 48.0)
    drop += sleeve * (9.43 + 0.19 * z)
    dy = y - level + drop + 0.33 * mid
    light = ease((dy + 1.29) / 2.54)
    wool = ink.tint(np.array([52.0, 57.0, 71.0]), np.array([149.0, 143.7, 137.8]), light)
    border = seam(dy, x + 0.43 * z)
    # Return the dark knitted collar across the shoulders. The tape on
    # top of it is separate geometry, as are the two white shirt points.
    bound = 1293.8 + 0.53 * a + 0.0018 * a * a + 8.31 * np.sin(a * 0.042)
    gate = ease((y - bound + 9.0) / 9.0) * ease((135.0 - a) / 32.0) * front
    ring = ease((137.0 - np.hypot(x * 1.14, z + 14.0)) / 23.0) * ease((y - 1351.0) / 41.0)
    stand = np.maximum(gate, ring) * plain
    wool = ink.tint(wool, np.array([47.0, 53.0, 69.0]), stand)
    # The twin tapes darken where they go over the pale panel.
    across = np.where(k < 1.5, (u - 1104.0) / 461.0, (u - 1576.0) / 461.0)
    azimuth = (across + 0.5) % 1.0 - 0.5
    neck = -15.0 + 8.0 * ease((a - 94.0) / 51.0)
    along = azimuth * 326.0 + 8.2 + side * 1.51
    # Keep both edges registered through the armhole, including the
    # slightly higher right shoulder. Farther down follow the cloth grain.
    turn = (
        sleeve
        * ease((0.236 - abs(azimuth)) / 0.15)
        * ease((y - 1306.0) / 42.0)
        * ease((183.0 - a) / 36.0)
    )
    tape = np.where(sleeve, along + (z - neck - along) * turn, z - neck)
    tape += 2.87 * np.sin(0.016 * y + side) + 0.15 * mid
    belt, thread = stripes(tape)
    clear = np.where(sleeve, 1.0, ease((a - 87.0) / 32.0) * ease((y - 1327.0) / 28.0))
    anchors = clear * ease((y - 913.0) / 15.0)
    stripe = ink.tint(np.array([147.0, 142.0, 139.0]), np.array([57.0, 62.0, 76.0]), light)
    wool = ink.tint(wool, stripe, belt * anchors)
    border += thread * anchors - 12.11 * bell(abs(tape), 17.0, 0.74) * anchors
    # Ribbing, flattened little cotton loops and interrupted top stitches.
    hem = np.where(sleeve, 925.7 + side * 1.3, 913.4 - 9.7 * ease((z - 6.0) / 81.0))
    rib_y = y - hem + 2.64 * np.sin(0.071 * x + 0.041 * z) + 0.26 * mid
    rib = ease((2.48 - rib_y) / 4.41)
    yarn = 4.71 * np.cos(1.9 * u + 0.14 * mid) + 2.14 * np.cos(0.98 * u - 0.17 * grain)
    yarn += 0.81 * np.sin(1.7 * v) * np.sin(1.9 * u)
    wool = ink.tint(wool, np.array([54.0, 56.0, 66.0]) + yarn[..., None], rib)
    border += seam(rib_y, u) - bell(rib_y, 2.6, 5.27) * 8.91
    placket = front * plain * ease((1294.0 - y) / 29.0)
    border += placket * (seam(a - 9.97, y) - 7.81 * bell(a, 5.71, 5.88))
    # Slanted welt pocket, bagged out near the hem.
    slit = a - 99.36 - 0.148 * (y - 1046.0) + 1.78 * np.sin(y * 0.043) + 0.31 * mid
    pocket = ease((y - 961.0) / 19.0) * ease((1138.0 - y) / 23.0) * front * plain
    border += pocket * (seam(slit + 7.4, y) + seam(slit - 5.12, y) - 29.5 * bell(slit, 2.86, 2.91))
    fray = edge * (29.3 + 8.3 * grain + 4.62 * mid)
    wool += (fray + border)[:, None]
    return ink.tint(wool, [7.4, 6.6, 9.1], ease((depth - 0.34) / 0.52))


def pants(data, noise):
    x, y, z, _nx, _ny, _nz, _ao, _depth, _edge, _k, u, _v = data.T
    _grain, mid, broad = noise
    front = ease((-z + 6.0) / 81.0)
    stain = bell(abs(x), 89.0, 49.0) * bell(y, 459.0, 102.0) * front
    faded = stain * (6.17 + 2.61 * mid + 1.97 * broad)
    crease = abs(x) - 84.0 - 0.031 * (y - 491.0) + 1.64 * np.sin(y * 0.061)
    press = front * (4.38 * bell(crease, 0.0, 8.3) - 3.54 * bell(crease, 8.71, 4.76))
    hem = seam(y - 93.0 + 1.7 * np.cos(0.054 * x), u) * 0.48
    piping = ease((abs(x) - 125.0) / 26.0) * seam(z - 9.4 + 0.023 * (y - 269.0), y) * 0.61
    return np.array([22.4, 23.7, 30.9]) + (faded + press + hem + piping)[:, None]


def trims(data, noise):
    x, y, z, nx, _ny, nz, _ao, _depth, edge, k, u, v = data.T
    fine, mid, _patch = noise
    shirt = (k >= 3.0) & (k <= 6.0)
    insert = k == 3.0
    stand = k == 4.0
    contrast = 19.21 * stand + 23.21 * insert - 9.11 * ((k == 5.0) | (k == 6.0))
    stripe = seam(abs(x) - 10.4, y) * insert
    base = np.array([145.0, 141.0, 136.0]) + (stripe - contrast)[:, None]
    # The band that turns into the shirt is almost unlit on the inside.
    inside = ease((-nx * x - nz * (z + 16.0) - 13.0) / 39.0) * stand
    base *= 1.0 - 0.42 * inside[:, None]
    shadow = stand * ease((z + 82.0) / 43.0) * ease((829.0 - v) / 20.0)
    base *= 1.0 - 0.72 * shadow[:, None]
    tip = (k == 5.0) | (k == 6.0)
    edge = np.where(k == 5.0, 642.0, 784.0) - v
    base += tip[:, None] * (seam(edge - 6.0, u) * 0.71 + 2.1 * np.cos(0.57 * u))[:, None]
    line = k == 9.0
    lapel = (k == 10.0) | (k == 11.0)
    d = np.where(line, abs(u - 1676.0), u - np.where(k == 10.0, 1702.0, 1776.0))
    teeth = ease((5.97 - d) / 2.0) * (line | lapel)
    pin = 1.0 - np.cos(v * np.where(line, 4.54, 4.27) + np.sign(u - 1676.0) * 1.41)
    trim = seam(d - 10.0, v) + 4.31 * np.cos(1.41 * d)
    cord = np.array([51.0, 56.0, 69.0]) + trim[:, None]
    metal = (
        np.array([128.0, 123.0, 117.0])
        + (21.4 * pin + 14.3 * fine - 61.0 * bell(d, 0.0, 1.32))[:, None]
    )
    cord = ink.tint(cord, metal, teeth)
    base = np.where(shirt[:, None], base, cord)
    base[k == 12.0] = [7.0, 6.0, 8.0]
    stud = (k == 13.0) | (k == 14.0)
    holes = bell(abs(u - 1877.0), 2.79, 1.23) * bell(v, 909.0, 1.79)
    base[stud] = np.array([117.0, 111.0, 103.0]) - (holes[stud] * 88.0)[:, None]
    clip = k > 14.0
    base[clip] = [103.0, 99.0, 91.0] + (11.0 * fine + 12.0 * mid + 23.0 * np.cos(0.26 * v))[
        clip, None
    ]
    return base


def weather(data, upper=body, lower=pants):
    x, y, z, _nx, _ny, _nz, ao, _depth, _edge, k, u, v = data.T
    k[:] = k.round()
    noise = mottle(x, y, z)
    fg, m, b = noise
    rgb = np.zeros((len(x), 3))
    for active, brush in [
        (k < 2.5, upper),
        ((k > 6.5) & (k < 8.5), lower),
        ((((k > 2.5) & (k < 6.5)) | (k > 8.5)), trims),
    ]:
        if active.any():
            rgb[active] = brush(data[active], [n[active] for n in noise])
    warp = np.cos(u * 2.45 + 0.2 * fg) * np.sin(v * 2.07 + 0.54 * m)
    dust = fg * 4.48 + 2.47 * m + 3.63 * b + 2.23 * warp
    fold = np.cos(0.041 * x + 0.051 * y) + 0.73 * np.cos(0.029 * z - 0.036 * x - 0.053 * y)
    spot = b + 0.58 * m + 0.4 * fg + 0.43 * fold
    dirt = ease((spot - 1.27) / 1.76)
    lining = rgb.mean(1)
    light = ease((lining - 68.0) / 48.0)
    patina = ink.tint(np.array([19.0, 16.1, 13.4]), np.array([-34.0, -37.0, -39.0]), light)
    weight = ease((lining - 8.0) / 22.0) * (1.0 - 0.61 * ease((k - 8.0) / 4.0))
    dust += 3.36 * fold + 1.64 * np.cos(0.174 * y + 0.131 * z + 0.79 * b)
    pant = (k == 7.0) | (k == 8.0)
    soil = bell(y, 142.0, 57.0) + bell(y, 483.0, 78.0) * ease((-z - 5.0) / 54.0)
    weight *= np.where(pant, 0.32 + 0.52 * soil, 1.0)
    color = rgb + weight[:, None] * (dirt[:, None] * patina + dust[:, None])
    return np.maximum(2.0, color * np.clip(1.0 - 1.17 * ao, 0.21, 1.0)[:, None])


def bake(a, labels, ao, index=1, paint=weather):
    p = a.parts[index]
    data = np.c_[
        p["POSITION"].astype(float) * 1000.0,
        p["NORMAL"],
        ao,
        labels,
        p["TEXCOORD_0"] * [2048.0, 1024.0],
    ]
    rgb = ink.raster(p, data, 2048, 1024, paint)
    ink.encode(a, 4, rgb)
    gain = np.full((1024, 2048), 0.026)
    gain[864:, 1650:] = 0.013
    ink.encode(a, 5, ink.bump(rgb, gain))
    material(a, index)["roughnessFactor"] = 0.883
