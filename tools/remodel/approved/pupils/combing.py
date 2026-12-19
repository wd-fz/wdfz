"""A parted crown and continuous curved sweeps fitted to the R05 skull in millimetres."""

import numpy as np
from finish_mesh import bell, ease, unit
from meshutil import vertex_normals, weld
from portrait.sportswear import surface
from scipy.interpolate import PchipInterpolator


def outline(phi):
    stations = [
        0,
        6,
        14,
        22,
        30,
        39,
        47,
        54,
        61,
        67,
        75,
        82,
        92,
        101,
        109,
        119,
        129,
        144,
        158,
        169,
        180,
    ]
    high = [
        1646.0,
        1645.0,
        1641.0,
        1635.0,
        1626.0,
        1616.0,
        1608.0,
        1597.0,
        1584.0,
        1578.0,
        1584.0,
        1594.0,
        1593.0,
        1573.0,
        1556.0,
        1547.0,
        1541.0,
        1529.0,
        1522.0,
        1520.0,
        1519.0,
    ]
    return PchipInterpolator(stations, high)(abs(phi))


def bound(phi):
    stations = [
        0,
        6,
        13,
        19,
        26,
        32,
        39,
        45,
        52,
        58,
        64,
        69,
        76,
        83,
        90,
        97,
        102,
        109,
        116,
        123,
        135,
        143,
        155,
        163,
        171,
        180,
    ]
    radii = [
        79.5,
        80.9,
        84.0,
        88.5,
        92.0,
        94.0,
        94.0,
        93.0,
        91.0,
        86.5,
        79.7,
        77.6,
        76.1,
        74.9,
        74.1,
        73.7,
        73.9,
        69.0,
        66.0,
        65.0,
        64.3,
        62.0,
        57.0,
        55.0,
        55.0,
        55.0,
    ]
    return PchipInterpolator(stations, radii)(abs(phi)) - 3.6 * bell(phi, -38.0, 19.0)


def rim_angle(phi):
    a = np.deg2rad(phi)
    h = outline(phi) + 2.1 * bell(phi, -39.0, 18.0) - 1.9 * bell(phi, 35.0, 10.0)
    h += 0.86 * np.sin(22.0 * a + 0.4) + 0.9 * np.cos(8.0 * a)
    return np.arcsin((h - 1590.0) / 115.0)


def surface_p(phi, f):
    # The signed angle is zero at the frontal parting. f is the arc towards the crown.
    phi, f = np.broadcast_arrays(phi, f)
    a = np.deg2rad(phi)
    top = 1590.0
    H = 115.0
    base = rim_angle(phi)
    lat = base + f * (np.pi * 0.5 - base)
    y = top + H * np.sin(lat)
    r0 = bound(phi)
    # The cap follows the skull at its lower edge, expanding towards the temples.
    far = 1.0 / np.hypot(np.sin(a) / 87.0, np.cos(a) / 111.0)
    far += 8.8 * ease((-np.cos(a) - 0.15) / 0.72)
    dist = (1.0 - np.exp(-8.2 * f)) * (1.0 - 0.03 * ease(f / 0.3))
    r = np.cos(lat) * ((1.0 - dist) * r0 / np.cos(base) + dist * far)
    x = r * np.sin(a)
    z = -r * np.cos(a)
    # A small asymmetric parting.
    part = x + 0.88 + 1.42 * np.sin(z * 0.065 + 0.21)
    eff = ease((y - 1628.0) / 39.0) * ease((29.0 - z) / 59.0)
    fall = (3.46 * bell(abs(part), 14.0, 10.8) - 3.32 * bell(part, 0.0, 3.02)) * eff
    roll = (
        0.76 * np.sin(8.0 * a + 12.0 * f + 0.78) + 0.53 * np.sin(22.0 * a + 11.0 * f + 0.65)
    ) * (np.maximum(0.0, np.cos(lat)) ** 1.9)
    dy = (0.63 * fall + 0.62 * roll) * ease((y - 1604.0) / 55.0)
    dx = 0.46 * np.sin(13.0 * a - 7.0 * f + 0.33) + 0.53 * np.sin(5.0 * a + 9.0 * f)
    x += np.sin(a) * roll + dx * np.cos(lat)
    z -= np.cos(a) * roll + fall * np.cos(lat) * 0.82
    return np.stack([x - 0.8, y + dy, z - 36.0], axis=-1)


def dome():
    phi = np.linspace(-180.0, 180.0, 113)
    f = np.arange(29.0)[:, None] / 28.0
    sheet = surface_p(phi, f)
    sheet[:, [-1]] = sheet[:, [0]]
    rim = sheet[0]
    tuck = rim.copy()
    a = np.deg2rad(phi)
    length = 12.0 + 4.0 * ease((abs(phi) - 50.0) / 60.0)
    tuck[:, 0] -= length * np.sin(a)
    tuck[:, 2] += length * np.cos(a)
    tuck[:, 1] -= 1.62 + 0.86 * np.cos(a)
    return np.vstack([sheet.reshape(-1, 3)[:-112], tuck])


def strand_bounds(phi):
    p = abs(phi)
    grid = np.array(
        [0.0, 17.0, 32.0, 47.0, 57.0, 65.0, 75.0, 85.0, 96.0, 110.0, 127.0, 145.0, 162.0, 180.0]
    )
    # Desired elevation of the upper and lower sweeps.
    low = [
        1649.0,
        1643.0,
        1631.0,
        1620.0,
        1612.0,
        1607.0,
        1604.0,
        1601.0,
        1598.0,
        1593.0,
        1586.0,
        1578.0,
        1572.0,
        1568.0,
    ]
    upper = [88.0, 83.0, 77.0, 70.0, 67.0, 64.0, 60.0, 55.0, 50.0, 43.0, 34.0, 24.0, 15.0, 6.0]
    lat = np.stack([np.arcsin((np.array(low) - 1590.0) / 115.0), np.deg2rad(upper)])
    base = rim_angle(phi)
    return (PchipInterpolator(grid, lat, axis=1)(p) - base) / (np.pi * 0.5 - base)


def part_uv(p):
    phi = np.linspace(-180.0, 180.0, 113)
    low, high = strand_bounds(phi)
    f = np.arange(29.0)[:, None] / 28.0
    k = (f - low) / (high - low)
    # Warp the grain along each sweep without compressing the back into the knot.
    a = np.deg2rad(abs(phi))
    lat = rim_angle(phi) + f * (np.pi / 2 - rim_angle(phi))
    tip = ease((k - 0.77) / 0.65)
    fan = np.cos(a) * np.cos(lat)
    u = 0.321 + 0.213 * np.arctan((k - 0.5) * 1.86)
    x = np.abs(np.cos(lat) * np.sin(a))
    u += tip * (0.753 - 0.278 * x - 0.129 * fan - u)
    u = np.minimum(0.762, u)
    v = 0.116 + 0.771 * abs(phi) / 180.0
    v = v + ease((lat - 1.03) / 0.54) * (0.5 - v)
    uv = np.stack([u, v], axis=-1)
    uv[:, [-1]] = uv[:, [0]]
    uv[-1, :, 0] = 0.75
    uv[-1, :, 1] = 0.5
    p["TEXCOORD_0"][:3278] = np.vstack([uv.reshape(-1, 2)[:-112], uv[0] - [0.014, 0.0]])


def sweep(phi, group):
    low, high = strand_bounds(phi)
    return low + group * (high - low)


def fibres(path, normal, width, ratio):
    along = unit(np.gradient(path, axis=1))
    side = unit(np.cross(along, normal))
    out = np.cross(side, along)
    section = np.stack([side, ratio * out, -side, -ratio * out], axis=2)
    return path[:, :, None] + section * width[:, :, None, None], out


def comb(a):
    p = a.by_name("R05_Wisps")
    # 28 rings with a split UV seam, a common pole and an inturned lower rim.
    sheet = dome()
    if len(sheet) != 3278 or len(p["POSITION"]) != 11982:
        raise ValueError("unexpected R05 crown layout")
    p["POSITION"][:3278] = sheet * 0.001
    points, faces, b = weld(sheet, p["indices"][:6384], 0.001)
    surface(p, slice(0, 3278), vertex_normals(points, faces)[b], np.ones(len(sheet)))
    part_uv(p)
    v = p["POSITION"].astype(float) * 1000.0
    orig = v[3278:].reshape(128, 17, 4, 3)
    radius = np.linalg.norm(orig[:, :, 0] - orig[:, :, 2], axis=2) * 0.5
    rng = np.random.default_rng(20261216)
    u = np.linspace(0.0, 1.0, 17)[None, :]
    sign = np.repeat([-1.0, 1.0], 64)[:, None]
    number = np.tile(np.arange(64), 2)[:, None]
    k = (number + rng.uniform(0.405, 0.595, (128, 1))) / 64.0
    phi = sign * PchipInterpolator(
        [0, 0.17, 0.33, 0.51, 0.68, 0.86, 1], [0.57, 29.0, 56.0, 86.0, 119.0, 153.0, 178.8]
    )(u)
    elevation = np.minimum(k / 0.715, 1.0)
    phi += sign * ease((elevation - 0.55) / 0.5) * 6.1 * (1.0 - ease(u / 0.32))
    lift = sweep(phi, elevation)
    lift += 0.0054 * np.sin(9.7 * u + 6.0 * elevation) * np.sin(np.pi * u)
    # Close the two fans across the back of the crown. Interpolate directions
    # in the sagittal plane to avoid a bald stripe behind the central part.
    over = np.maximum(0.0, (k - 0.715) / 0.285)
    high = rim_angle(phi)
    theta = high + (np.pi * 0.5 - high) * lift
    sx = np.cos(theta) * np.sin(np.deg2rad(phi))
    back = np.arctan2(-np.cos(theta) * np.cos(np.deg2rad(phi)), np.sin(theta))
    sx = np.arcsin(sx) + sign * 0.149 * np.sin(u * np.pi) * np.exp(-u * 3.0) * ease(
        (elevation - 0.72) / 0.28
    )

    sx = np.sin(sx * (1.0 - over) + sign * (0.025 + 0.013 * u) * over)
    root = 0.44 + (1.2 - 0.44) * u
    back = back * (1.0 - over) + root * over
    phi = np.rad2deg(np.arctan2(sx, -np.cos(np.arcsin(sx)) * np.sin(back)))
    base = rim_angle(phi)
    lift = (np.arcsin(np.cos(np.arcsin(sx)) * np.cos(back)) - base) / (np.pi * 0.5 - base)
    core = surface_p(phi, lift)
    normal = unit((core - [-0.8, 1590.0, -36.0]) / [87.0**2, 115.0**2, 112.0**2])
    wave = np.maximum(0.0, np.sin(np.pi * u))
    # Stagger the fine rises to stop neighbouring tufts intersecting.
    rise = (
        1.35 * ease((over - 0.51) / 0.43) * (number % 3 - 1) * ease((0.4 - u) / 0.23)
        + (number % 3) * 1.28
    )
    relief = 0.54 * wave**0.66 + (0.52 + rise) * wave**0.38
    relief += rng.uniform(-0.082, 0.082, (128, 1)) * wave**0.4
    relief -= 0.42 + 0.41 * ease((u - 0.86) / 0.14)
    path = core + relief[:, :, None] * normal
    radius = np.minimum(0.85 * radius, 0.87 * (0.17 + 0.83 * wave**0.56))
    radius *= 1.0 + 0.45 * ease((u - 0.81) / 0.19) * over**2
    curl, n = fibres(path, normal, radius, 0.437)
    mask = slice(3278, None)
    p["POSITION"][mask] = curl.reshape(-1, 3) * 0.001
    uv = p["TEXCOORD_0"][mask].reshape(128, 17, 4, 2)
    uv[:, :, :, 0] = uv[:, :, :, 0].mean(2, keepdims=True) + 0.0066 * np.array(
        [1.0, 0.0, -1.0, 0.0]
    )
    surface(
        p,
        mask,
        unit(0.81 * n[:, :, None] + 0.19 * unit(curl - path[:, :, None])).reshape(-1, 3),
        np.ones(128 * 17 * 4),
    )
