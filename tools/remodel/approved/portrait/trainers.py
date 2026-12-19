"""R03 court shoes and navy trousers. Work in millimetres on the
final shape so that the cuff, laces and canvas are separate materials
inside the same existing UVs and two shared maps.
"""

import numpy as np
from scipy.sparse.csgraph import dijkstra

from finish_mesh import bell, ease, unit
from meshutil import adjacency

from .crew import boundaries
from .footwear import layers


def fields(p, actor):
    data = np.zeros((len(p["POSITION"]), 11))
    for i, _, mask, index, v, t, _ in layers(actor):
        if i == 1:
            e = boundaries(t)
            edge = e[v[e, 1] < 240.0]
            A = adjacency(t, len(v))
            k, j = A.nonzero()
            A.data[:] = np.linalg.norm(v[k] - v[j], axis=1)
            h = dijkstra(A, indices=edge, min_only=True)
            data[mask, 0] = 2.0
            data[mask, 1] = h[index]
        elif i in (2, 4):
            data[mask, 0] = 3.0
        else:
            data[mask, 0] = 4.0
    data[:, 4:7] = p["NORMAL"]
    data[:, 7:11] = p["TANGENT"]
    return data


def denim(P, rgb, normal):
    x, y, z, _, hem = P[:, :5].T
    a = abs(x)
    grain = np.sin(2.1 * x - 1.96 * z + 2.55 * y) + 0.69 * np.cos(y * 1.45 + 0.84 * z + x * 1.74)
    edge = bell(hem, 7.0, 1.25) + 0.55 * bell(hem, 11.0, 1.35)
    # The sheet shows one slightly faded side seam. Follow the
    # forward slope of the shin toward the kneecap.
    line = np.where(x > 0.0, 16.0, -7.0) - 45.0 * bell(y, 460.0, 201.0) - 13.0 * ease((y - 562.0) / 150.0)
    distance = z - line
    outer = ease((a - 88.0) / 34.0)
    welt = bell(distance, 0.0, 2.24) * outer
    seam = bell(distance, 2.5, 1.39) * outer
    replace = np.maximum.reduce(
        [ease((72.0 - hem) / 45.0), ease((y - 872.0) / 46.0), ease((y - 677.0) / 59.0) * outer]
    )
    if normal:
        u = np.sin(y * 0.91 - x * 1.6 + z * 1.33) * 3.27 + 4.7 * (welt - seam)
        v = grain * 2.64 + 4.36 * edge
        layer = np.c_[128.0 + u, 128.0 + v, 254.7 - 0.002 * (u * u + v * v)]
        return rgb + (layer - rgb) * (0.07 + 0.84 * replace)[:, None]
    fold = np.clip(rgb[:, 2] - 43.0, -20.0, 16.0)
    amount = fold * (0.83 - 0.48 * replace)
    amount += 1.51 * np.sin(0.07 * y + 0.013 * z) + 1.81 * np.cos(0.113 * x + 0.043 * y + 0.082 * z)
    amount += 2.1 * np.cos(0.063 * x + 0.088 * z + 0.09 * y) * ease((142.0 - hem) / 89.0)
    amount += 6.2 * welt - 3.8 * seam + edge * (4.8 + 2.43 * np.sin(1.47 * x + 2.3 * z))
    amount -= 4.4 * bell(hem, 0.5, 4.0) + 8.2 * ease((y - 872.0) / 67.0)
    navy = np.array([27.0, 32.0, 43.0]) + (amount + 1.2 * grain)[:, None] * np.array([0.79, 0.87, 1.0])
    return rgb + (navy - rgb) * np.maximum(0.26, replace)[:, None]


def design(v, N, colour):
    x, y, z = v.T
    right = x > 0.0
    d = z - np.where(right, 29.0, -15.0)
    # Padded tongue is slightly inboard of the toe centre.
    fore = bell(d, -91.0, 80.0)
    cx = np.where(right, 91.0 + 9.2 * fore, 95.0 + 12.2 * fore)
    u = abs(x) - cx
    a = abs(u)
    # The sole turns up at the toe and at the back. The two shoes
    # have subtly different rises even in their unposed state.
    nose = ease((-d - 121.0) / 49.0)
    H = y - 8.5 * nose - 3.6 * ease((d - 39.0) / 29.0) - np.where(right, -1.0, 1.4)
    tread = 1.0 - ease((H - 9.6) / 1.83)
    sole = 1.0 - ease((H - 21.7) / 1.55)
    bottom = 1.0 - ease((H - 4.8) / 2.1)
    foxing = bell(H, 17.6, 1.27) + 0.68 * bell(H, 7.5, 1.34)
    bumper = nose * ease((17.6 - a) / 6.8) * ease((32.0 - H - a * 0.42) / 3.5)
    facing = ease((N[:, 1] + 0.01) / 0.57) * ease((y - 26.0) / 19.0) * ease((-d - 26.0) / 18.0)
    vamp = d + 121.0 - 0.0065 * u * u
    cap = bell(vamp, 0.0, 1.83) * facing
    # Double topstitch along the quarters, arched saddle and heel pad.
    # Follow the outside of each last, taper before the tongue.
    outer = ease((a - 13.0) / 19.0) * ease((H - 18.0) / 6.0)
    line = H - 29.0 - 0.0017 * (d + 72.0) ** 2
    flap = d + 52.0 + 0.58 * (H - 30.0) - 0.011 * (H - 30.0) ** 2
    counter = d - 22.0 + 0.34 * (H - 30.0)
    inset = H - 41.0 - 0.0041 * (d + 60.0) ** 2
    panel = ease((11.0 - flap) / 26.0) * ease((d + 152.0) / 11.0) * ease((inset + 6.0) / 7.0)
    seam = (bell(flap, 0.0, 1.61) + bell(counter, 0.0, 1.72) + bell(line, 0.0, 1.86)) * outer
    dbl = (bell(flap, 5.1, 1.06) + bell(counter, -5.1, 1.06) + bell(line, 3.9, 1.15)) * outer
    toe = bell(inset, 0.0, 1.53) * outer * ease((-d - 52.0) / 28.0)
    heel = ease((d - 3.0) / 20.0) * ease((H - 23.0) / 12.0)
    strap = (
        bell(a, 13.0, 1.52) * ease((d - 42.0) / 16.0) * ease((H - 20.0) / 9.0)
    )  # Alternate the upper lace at each crossing. Parallel backing
    # cuts the chalk-white line before it can spill onto a sidewall.
    run = (d + 110.0) / 13.2
    span = 16.8 + 1.36 * run
    edge = a - span
    zone = ease((run + 0.46) / 0.42) * ease((5.49 - run) / 0.46) * facing
    quarter = ease((7.4 - edge) / 3.3) * zone
    border = bell(edge, 5.42, 0.91) * zone
    row = np.rint(run)
    grommet = np.hypot(edge, (run - row) * 14.6)
    eye = ease((4.7 - grommet) / 1.68) * zone
    hole = ease((2.97 - grommet) / 1.95) * zone
    across = np.clip(0.5 * u / np.maximum(span, 4.0), -0.52, 0.52)
    phase = np.mod(run, 1.0) - 0.5
    da = abs(phase - across) * 16.0
    db = abs(phase + across) * 16.0
    band = ease((2.0 - edge) / 2.5) * ease((run + 0.11) / 0.18) * ease((5.11 - run) / 0.18) * facing
    over = np.where((np.floor(run) % 2.0) == 0, da, db)
    under = np.where((np.floor(run) % 2.0) == 0, db, da)
    low = ease((3.6 - under) / 1.97) * band
    high = ease((3.63 - over) / 1.98) * band
    lace = np.maximum(low, high)
    stripe = np.cos((line + flap) * 1.54)
    if not colour:
        return (
            0.54 * sole
            + 0.12 * tread
            - 0.24 * foxing
            + 0.35 * heel
            - 0.28 * seam
            + 0.1 * dbl
            - 0.22 * toe
            - 0.23 * strap
            + 0.52 * bumper
            - 0.17 * cap
            + 0.21 * quarter
            - 0.15 * border
            + 0.19 * eye
            - 0.41 * hole
            + lace * 0.81
            + 0.37 * high
            + seam * 0.071 * stripe
        )
    texture = np.sin(x * 2.8 + 0.7 * z + 1.2 * y) + 0.49 * np.sin(1.71 * x + 0.95 * z - 2.2 * y)
    speck = np.cos(0.24 * z - 0.12 * x + np.sin(0.18 * y)) + 0.54 * np.sin(
        x * 1.02 + z * 0.577 + 1.17 * y
    )
    weather = 0.84 * np.sin(0.17 * y + 0.128 * d + 0.37 * u) + speck + 0.29 * np.sin(0.52 * x + 0.26 * z)
    dusty = bell(y, 22.0, 12.0) + 0.47 * bell(d, -136.0, 34.0) + 0.53 * heel
    shade = 1.31 * texture + 3.1 * weather - 8.2 * dusty - 6.7 * outer - 7.4 * panel * outer
    shade -= (
        8.5 * bell(vamp, -1.0, 3.1) * facing
        + 32.2 * seam
        + 23.5 * cap
        - 4.4 * heel
        + 24.7 * toe
        + 24.5 * strap
    )
    shade += (8.8 + 13.2 * stripe) * dbl - 14.1 * border + 5.9 * np.cos((d - 0.5 * H) * 0.21) * outer
    shade -= 22.2 * quarter + 24.0 * bell(edge, 1.4, 4.2) * zone
    shade += 21.0 * eye - 103.0 * hole
    shade -= 29.0 * band * np.maximum(bell(under, 0.0, 4.0), bell(over, 0.0, 4.0))
    shade += lace * (39.0 + 3.44 * np.sin(0.93 * u + 2.17 * d)) + 13.0 * high
    # Low stitched foxing, slightly dirtier along the contact surface.
    upper = np.array([181.0, 180.0, 176.0]) + shade[:, None]
    rubber = (165.0 - 33.0 * tread - 36.0 * bottom - 42.0 * foxing + 2.53 * texture + 7.68 * weather)[
        :, None
    ] + np.array([5.0, 2.0, -4.0])
    rubber -= bottom[:, None] * np.maximum(0.0, np.cos(d * 1.04 + abs(u) * 0.66))[:, None] * 17.0
    colour = upper + (rubber - upper) * sole[:, None]
    colour += (132.0 + weather[:, None] * 5.8 + 3.8 * np.cos(1.72 * u[:, None]) - colour) * bumper[
        :, None
    ]
    grime = ease((47.0 - H) / 34.0) * np.maximum(0.0, 0.91 * speck + 0.52 * texture)
    return colour - grime[:, None] * np.array([5.0, 7.0, 8.0])


def apply(P, src, normal):
    tag = np.rint(P[:, 3]).astype(int)
    m = tag == 2
    if m.any():
        src[m] = denim(P[m], src[m], normal)
    m = tag == 4
    if m.any() and not normal:
        x, y, z = P[m, :3].T
        src[m] = (
            np.array([34.0, 38.0, 43.0])
            + (3.1 * np.sin(x * 2.0 + z * 1.54) + 0.71 * np.sin(0.89 * y))[:, None]
        )
    m = tag == 3
    if m.any():
        xyz = P[m, :3]
        N = unit(P[m, 7:10])
        if normal:
            T = unit(P[m, 10:13])
            B = unit(np.cross(N, T)) * P[m, 13:14]

            def slope(axis):
                a = design(xyz - 0.65 * axis, N, False)
                b = design(xyz + 0.65 * axis, N, False)
                return (a - b) / 1.3

            src[m] = 127.5 + 127.5 * unit(np.c_[slope(T), slope(B), np.ones(len(xyz))])
        else:
            src[m] = design(xyz, N, True)
    return src
