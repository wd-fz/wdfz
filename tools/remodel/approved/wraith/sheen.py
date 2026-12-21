"""Directional hair break-up shared by the scalp and damp locks."""

import numpy as np
from meshutil import vertex_normals, weld
from pupils.shape import bell, ease, unit
from scipy.ndimage import gaussian_filter

from .chart import install
from .ink import encode


def atlas():
    t, a = np.mgrid[0.0:1.0:292j, -np.pi : np.pi : 768j]
    rng = np.random.default_rng(8111)
    col = a + (0.66 * np.sin(a + 0.27) + 0.075 * np.cos(3.0 * a - 0.29)) * (0.47 - t)
    col += 0.056 * np.sin(a * 3.0 + t * 5.0) + 0.009 * np.sin(a * 11.0 + t * 8.0)
    col += 0.006 * np.cos(a * 17.0 - t * 9.0)
    # Vary both wavelength and strength across a clump to avoid
    # evenly spaced glints on the side and back profiles.
    flicker = np.sin(11.0 * col + 7.0 * t) + np.sin(29.0 * col - 6.0 * t)
    bark = 1.9 * np.cos(47.0 * col + 4.0 * np.sin(8.0 * t)) + 0.83 * np.cos(62.0 * col + 5.0 * t)
    phase = col + 0.0052 * np.cos(31.0 * col + 4.0 * t)
    glint = np.sin(177.0 * phase + 7.0 * t) + np.cos(233.0 * phase - 14.0 * t)
    light = bell(t, 0.52 + 0.13 * np.sin(7.0 * col), 0.31) * 0.87 + 0.57
    streak = 43.0 * ease((glint - 0.52) / 1.24) * light
    ash = 10.0 + 4.5 * flicker + 2.8 * bark + 2.89 * glint + streak
    ash += rng.standard_normal(ash.shape) * 2.5
    rgb = np.empty((384, 768, 3))
    rgb[:292] = np.maximum(ash[..., None], 3.8) * [0.93, 1.0, 1.24]
    rgb[:292] += np.array([0.1, 0.8, 2.45])
    rgb[292:300] = rgb[291]
    for j in range(7):
        y, x = np.mgrid[:12, :768]
        l = x / 768.0
        w = y - 5.5
        phase = 2.0 * np.pi * (1.15 * l + 0.12 * j)
        grain = gaussian_filter(rng.standard_normal(l.shape), (0.17, 12.0))
        wave = 2.6 * np.cos(w * 1.9 - 1.3 * np.sin(phase))
        shine = bell(l, 0.39 + 0.20 * np.sin(j * 5.0), 0.13 + 0.067 * np.sin(j * 1.77))
        tone = 9.0 + j * 1.6 + wave + 16.0 * grain - 4.0 * np.abs(w) / 6.0
        tone += shine * (5.0 + 1.62 * j + 4.0 * np.sin(2.6 * w + phase))
        tone *= 0.64 + 0.36 * ease((1.0 - l) / 0.26)
        rgb[300 + j * 12 : 312 + j * 12] = np.maximum(4.0, tone[..., None]) * [0.91, 0.97, 1.15] + [
            0.0,
            0.47,
            2.45,
        ]
    return rgb


def lane(v, group):
    n, m, lane = [(11, 4, 0), (9, 4, 2), (8, 3, 3), (7, 3, 4)][group]
    total = len(v) // (m * n)
    j, i, k = np.mgrid[:total, :n, :m]
    t = i / (n - 1.0)
    x = t * (0.83 + 0.12 * np.cos(j * 2.64)) + 0.02 + 0.11 * (0.5 - 0.5 * np.cos(j * 2.64))
    y = 306 + 12.0 * (lane + j % 3) + 4.1 * np.cos(k * 2.0 * np.pi / m + 0.36)
    return np.stack([x, y / 384.0], axis=-1).reshape(-1, 2)


def hair(a, top, sets, start=13, roughness=(0.81, 0.615, 0.55), pigment=(0.53, 0.29, 0.17)):
    q, f, uv = top
    u, t, b = weld(q, f, tol=0.0001)
    norm = vertex_normals(u, t)[b]
    side = unit(np.cross(norm, [0.0, 1.0, 0.0]))
    along = np.cross(side, norm)
    phi = (2.0 * uv[:, 0] - 1.0) * np.pi
    row = uv[:, 1]
    twist = 0.194 * np.sin(21.0 * phi + 5.0 * row) + 0.117 * np.cos(33.0 * phi - 11.0 * row)
    var = 0.107 * np.sin(14.0 * phi + 22.0 * row)
    fields = side * twist[:, None] + along * var[:, None]
    shaded = unit(norm + fields * ease((row - 0.04) / 0.20)[:, None])
    install(a.parts[start], q, f, uv * [1.0, 289.0 / 384.0] + [0.0, 1.0 / 384.0], shaded)
    for index, jobs in [(start + 1, [0, 1, 2]), (start + 2, [3])]:
        V = []
        F = []
        U = []
        for j in jobs:
            v, t = sets[j]
            F.append(t + sum(map(len, V)))
            V.append(v)
            U.append(lane(v, j))
        install(a.parts[index], np.vstack(V), np.vstack(F), np.vstack(U))
    index = a.doc["materials"][a.specs[start]["material"]]["pbrMetallicRoughness"]["baseColorTexture"]["index"]
    for j, rough in enumerate(roughness, start):
        pbr = a.doc["materials"][a.specs[j]["material"]]["pbrMetallicRoughness"]
        pbr.update(
            baseColorTexture={"index": index},
            baseColorFactor=[1.0, 1.0, 1.0, 1.0],
            roughnessFactor=rough,
        )
        pbr["metallicFactor"] = pigment[j - start]
    encode(a, a.doc["textures"][index]["source"], atlas())
