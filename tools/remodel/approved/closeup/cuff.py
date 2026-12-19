"""Frayed sleeve and rolled cuff of the reaching hand."""

from io import BytesIO

import numpy as np
from hollow.glaze import material
from meshutil import vertex_normals
from PIL import Image
from pupils.shape import bell, ease, unit
from scipy.ndimage import gaussian_filter
from wraith import chart
from wraith.ink import bump, encode


def fixed(p, v, t, u, n=None):
    chart.install(p, v, t, u, n)
    p["JOINTS_0"] = np.zeros((len(v), 4), dtype=np.uint8)
    w = np.zeros((len(v), 4), dtype="f")
    w[:, 0] = 1.0
    p["WEIGHTS_0"] = w


def hem():
    rows = np.array(
        [
            [72.0, 31.5],
            [57.0, 30.1],
            [52.0, 31.2],
            [51.4, 34.9],
            [54.0, 36.5],
            [63.0, 37.2],
            [74.0, 37.8],
            [77.0, 38.1],
            [75.0, 41.0],
            [78.0, 42.4],
            [93.0, 43.3],
            [117.0, 46.7],
            [149.0, 50.0],
            [149.0, 44.0],
        ]
    )
    z, r = rows.T[:, :, None]
    a = np.arange(72)[None, :] * np.pi / 36.0
    fold = (
        1.12 * np.sin(7.0 * a + 0.021 * z)
        + 0.71 * np.sin(13.0 * a - 0.017 * z)
        + 0.32 * np.sin(17.0 * a + 0.026 * z)
    )
    tear = (
        np.sin(6.0 * a + 0.13 * z) + 0.62 * np.cos(13.0 * a + 0.042 * z) + 0.23 * np.cos(26.0 * a)
    )
    z = z + tear * (1.88 + 0.45 * bell(z, 77.0, 4.71))
    r = r + fold
    x = 0.095 * z + np.sin(a) * r
    y = 0.064 * z + np.cos(a) * r
    v = np.stack([x, y, z], axis=-1)
    grid = np.arange(14 * 72).reshape(14, 72)
    closed = np.c_[grid, grid[:, 0]]
    loops = np.arange(14 * 73).reshape(14, 73)
    i = loops[:-1, :-1].ravel()
    t = np.vstack([np.c_[i, i + 73, i + 1], np.c_[i + 1, i + 73, i + 74]])
    p = v.reshape(-1, 3)
    n = vertex_normals(p, closed.ravel()[t])
    u = np.stack(np.meshgrid(np.arange(73) / 72.0, np.linspace(0.02, 0.98, 14)), axis=-1).reshape(
        -1, 2
    )
    return (p[closed.ravel()], t, u, n[closed.ravel()]), v


def loose(v):
    # Individual frays follow the rolled edge instead of cutting across
    # it. Place their roots on the turn and pull the ends outwards.
    vs = []
    fs = []
    us = []
    step = np.arange(4.0)
    theta = step * np.pi * 0.5
    ids = np.arange(12).reshape(3, 4)
    a, b = ids[:-1].ravel(), np.roll(ids, -1, axis=1)[:-1].ravel()
    t = np.vstack([np.c_[a, b, a + 4], np.c_[b, b + 4, a + 4]])
    for j in range(34):
        segment = 3 if j < 18 else 8
        i = (4 * j + 1 + (j % 3)) % 72
        main = v[segment, i]
        r = unit(main - np.array([0.095 * main[2], 0.064 * main[2], main[2]]))
        side = np.array([r[1], -r[0], 0.0])
        fly = np.cos(2.129 * j)
        length = 4.8 + 5.74 * (0.5 + 0.5 * np.sin(2.89 * j))
        points = main[None, :] + np.array(
            [[0.76, 0.0, 0.0], [1.61, 1.2 * fly, -length * 0.47], [2.46, 3.91 * fly, -length]]
        ) @ np.array([r, side, [0.0, 0.0, 1.0]])
        axis = unit(np.gradient(points, axis=0))
        along = unit(np.cross(axis, r))
        lateral = np.cross(along, axis)
        tube = (
            along[:, None, :] * np.cos(theta)[None, :, None]
            + lateral[:, None, :] * np.sin(theta)[None, :, None]
        )
        q = points[:, None, :] + np.array([0.51, 0.39, 0.21])[:, None, None] * tube
        vs.append(q.reshape(-1, 3))
        fs.append(t[:, ::-1] + j * 12)
        us.append(
            np.stack(np.meshgrid(np.linspace(0.07, 0.45, 4), [0.13, 0.47, 0.87]), axis=-1).reshape(
                -1, 2
            )
        )
    return np.vstack(vs), np.vstack(fs), np.vstack(us)


def dress(a):
    cuff, v = hem()
    fixed(a.parts[2], *cuff)
    fixed(a.parts[3], *loose(v))
    tex = np.asarray(Image.open(BytesIO(a.g.image_bytes(2))), float)
    source = gaussian_filter(tex, (2.1, 4.0, 0.0), mode=("reflect", "wrap", "nearest"))
    y, x = np.mgrid[:256, :256]
    wrap = 2.0 * np.pi * x / 256.0
    row = (y - 5.0) / 18.93
    rng = np.random.default_rng(602701)
    wave = 0.62 * np.sin(wrap * 9.0 + row * 0.11) + 0.48 * np.cos(wrap * 16.0 - row * 0.21)
    seam = bell(row, 7.94, 0.122) + bell(row, 3.76, 0.146)
    shade = 1.0 - 0.39 * bell(row, 7.23, 0.4) - 0.23 * bell(row, 12.9, 0.6) + 0.16 * wave
    lint = (
        3.8 * rng.normal(size=row.shape)
        + 2.6 * np.cos(wrap * 92.0) * np.sin(row * 16.0)
        + seam * 31.0
    )
    high = np.array([104.0, 98.0, 92.0])
    low = np.array([45.0, 45.0, 49.0])
    color = low + (high - low) * ease((8.12 - row) / 0.28)[:, :, None]
    pix = (color * 0.75 + source * 0.25) * shade[:, :, None] + lint[:, :, None]
    encode(a, 2, pix)
    encode(a, 3, bump(pix, 0.021))
    material(a, 1).update(baseColorFactor=[0.173, 0.137, 0.114, 1.0], roughnessFactor=0.48)
    material(a, 3).update(baseColorFactor=[0.17, 0.14, 0.11, 1.0])
