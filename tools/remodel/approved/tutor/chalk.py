"""Soft chalk falling from the right shoulder into the cardigan's dense rib."""

import numpy as np
from pupils.shape import bell, ease
from pupils.tone import LATTICE
from scipy.ndimage import map_coordinates
from wraith import ink
from wraith.broadcloth import topstitch


def deposit(d, grain, pic):
    x, y, z, nx, ny, nz, ao, lining, rim, i, u, v = d.T
    fine, mid, blot = grain
    front = ease((-z - 42.0) / 57.0)
    rear = ease((z - 42.0) / 51.0)
    # The former right breast was mirrored. Read just the broken
    # white trail, with the shoulder and the lapel excluded.
    h = 380.4 + 0.918 * x + 1.5 * mid
    k = 375.1 - 1.74 * (y - 1243.0) + 2.7 * blot
    residue = ink.sample(pic, h, k).mean(1)
    dust = np.clip(residue - 31.3, 0.0, 97.0)
    limit = (
        ease((x - 51.0) / 27.0)
        * ease((144.0 - x) / 24.0)
        * ease((y - 992.0) / 45.0)
        * ease((1438.0 - y) / 52.0)
    )
    cloud = dust * front * limit * 0.922
    fall = map_coordinates(LATTICE, (x * 0.156, y * 0.022, z * 0.109), order=1, mode="grid-wrap")
    streak = map_coordinates(LATTICE, (x * 0.039, y * 0.008, z * 0.047), order=1, mode="grid-wrap")
    dry = ease((0.67 * fall + 0.71 * mid + 0.5 * blot + 0.3 * fine + 0.41) / 2.0)
    lint = ease((fine + 0.34 * mid + 0.54 * blot - 1.31) / 2.1)
    grit = ease((mid + 0.65 * fine + 0.53 * streak + 0.44 * fall - 1.94) / 1.6)
    edge = bell(y, 1434.0 - 0.33 * (abs(x) - 96.0) + 0.08 * z + 5.1 * blot, 47.0) * ease(
        (abs(x) - 46.0) / 88.0
    )
    edge *= 0.68 + 0.41 * ease((ny + 0.08) / 0.81)
    smudge = (
        bell(x, 97.1 + 0.095 * (y - 1244.0) + 2.73 * streak, 30.0) * bell(y, 1246.0, 194.0) * front
    )
    stream = bell(x, 112.3 - 0.114 * (y - 1290.0), 29.0) * rear * bell(y, 1342.0, 99.0)
    group = smudge + 0.91 * edge + 0.57 * stream
    cloud += group * (7.84 + 15.3 * dry + 29.1 * grit + 6.13 * mid + 5.23 * fall)
    line = x - 86.5 + 0.022 * (y - 1091.0) + 2.14 * streak
    streaks = bell(line, 0.0, 1.3) + 0.71 * bell(line, -6.0, 1.61) + 0.4 * bell(line, 12.0, 3.53)
    cloud += streaks * front * bell(y, 1121.0, 148.0) * (10.58 * dry + 9.31 * grit)
    cloud += lint * (3.9 + 3.31 * dry) + grit * (9.2 + 6.72 * dry)
    return cloud * (0.65 + 0.29 * ease((y - 954.0) / 352.0) + 0.18 * front)


def surface(d, grain, pic):
    x, y, z, nx, ny, nz, ao, lining, rim, i, u, v = d.T
    fine, mid, blot = grain
    part = np.rint(i).astype(int)
    trunk = part == 0
    sleeve = (part == 1) | (part == 2)
    pocket = (part == 9) | (part == 10)
    facing = (part == 13) | (part == 14)
    run = np.where(trunk, np.minimum(u - 7.0, 1090.0 - u), u)
    height = np.where(sleeve, y - 0.23 * z, y - 0.04 * x)
    # Local pitch along each panel, including the rounded crease at
    # the top of each pocket and the two edges of the facing.
    cross = height * 1.46 + 0.93 * np.sin(0.043 * run + 0.079 * height) + 0.21 * mid
    yarn = run * 1.68 + 0.78 * np.sin(0.071 * height + run * 0.29) + 0.19 * mid
    stitch = np.sin(yarn + 1.23 * np.cos(cross)) + 0.67 * np.cos(1.2 * yarn - 0.56 * cross)
    nap = 1.64 * stitch + 2.51 * fine + 1.95 * mid + 2.03 * blot
    comb = 1.24 * run + 0.33 * np.sin(0.06 * height + 0.39 * run) + 0.11 * mid
    rib = 8.11 * np.cos(comb) - 2.51 * np.cos(2.0 * comb)
    band = np.where(trunk, ease((v - 917.0) / 22.0), ease((v - 428.0) / 18.0) * sleeve)
    seam = np.where(trunk, topstitch(v - 923.0, u), topstitch(v - 433.0, u) * sleeve)
    edge = run - 17.3 - 7.31 * ease((y - 1239.0) / 104.0)
    placket = trunk * ease((v - 32.0) / 23.0) * (1.0 - ease((edge + 1.7) / 5.0))
    seam += trunk * (topstitch(edge, y) + 0.73 * topstitch(v - 54.0, run))
    seam += placket * (5.5 * np.cos(1.22 * y + 0.26 * blot + 0.048 * x) + 1.9)
    seam += sleeve * ease((abs(x) - 200.0) / 21.0) * topstitch(z + 16.0 - 0.05 * (y - 1132.0), y)
    c = np.where(part == 9, u - 1660.0, u - 1783.0)
    inset = np.minimum(np.minimum(c, 111.0 - c), 958.0 - v)
    pocket_band = 1.0 - ease((v - 882.0) / 4.5)
    seam += pocket * (
        topstitch(inset - 1.7, y) + topstitch(v - 878.0, u) + pocket_band * (rib + 7.22)
    )
    edge = u - np.where(part == 13, 206.0, 780.0)
    lapel = np.minimum(edge, 108.0 - edge)
    seam += facing * (topstitch(lapel - 3.46, y) + 8.42 + 3.15 * np.sin(0.94 * y + 0.28 * x))
    # Break up the chalk at the highest folds before it crosses the
    # sleeve seam. Dust in the lip sits over dark, exposed backing.
    chalk = deposit(d, grain, pic)
    dry = ease((0.58 * blot + 0.56 * mid + 0.52 * fine - 0.11) / 1.13)
    wear = (
        bell(y + z * 0.24, 1014.0, 123.0) * sleeve * (0.59 + ease((nx * np.sign(x) + 0.17) / 0.87))
    )
    light = wear * (ny * 8.75 + dry * 3.72) + 3.21 * ny
    base = np.array([27.1, 27.8, 32.2]) + (nap + seam * 0.84 + band * (rib - 1.24) + light)[:, None]
    base += chalk[:, None] * [0.991, 1.0, 1.054]
    # Raglan seam and dark gaps inside both pocket mouths.
    press = np.maximum(0.0, 1.0 - lapel / 7.8)
    outer = ease((edge - 74.0) / 27.0)
    base += (facing * press * (6.4 - 14.7 * outer))[:, None]
    base -= (pocket * bell(v, 865.0, 3.07) * 13.2)[:, None]
    roll = (bell(v, 951.0, 8.75) - 0.8 * bell(v, 935.0, 8.72)) * pocket
    base += (roll * 4.4 + 3.9 * ny + 3.26 * band)[:, None]
    backing = np.array([10.0, 9.0, 12.0]) + (nap * 0.58 + dry * 4.13)[:, None]
    base = ink.tint(base, backing, lining)
    raw = rim * (14.7 + 16.31 * dry + 8.72 * mid + 7.16 * fine + 25.21 * ease((ny + 0.17) / 0.9))
    return base + raw[:, None] * [1.03, 1.0, 1.07]
