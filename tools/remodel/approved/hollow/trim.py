"""Raised pocket welts, epaulettes, buckled cuffs and the button facing."""

import numpy as np
from pupils.shape import ease, unit
from scipy.ndimage import map_coordinates
from wraith import bind, insignia
from wraith.linen import grid


def tex(x, y, w, h, u, s):
    return np.stack(np.meshgrid(x + w * s, y + h * u), axis=-1).reshape(-1, 2) / [2048.0, 1024.0]


def follow(sheet, row, col):
    return np.stack(
        [
            map_coordinates(k, np.broadcast_arrays(row, col), order=1, mode="nearest")
            for k in sheet.transpose(2, 0, 1)
        ],
        axis=-1,
    )


def pockets(coat):
    sheet = coat[0][: 60 * 69].reshape(60, 69, 3)
    s = np.array([0.0, 0.048, 0.16, 0.39, 0.61, 0.84, 0.957, 1.0])
    u = np.r_[0.0, 0.014, 0.053, np.linspace(0.15, 0.84, 8), 0.94, 0.986, 1.0]
    a = s[None, :]
    b = u[:, None]
    for side, x in [(1, 210.0), (-1, 785.0)]:
        col = 6.51 + 3.59 * b + a * 3.12
        row = 24.06 + 8.37 * b - 0.88 * a + 0.18 * np.sin(3.42 * b + side)
        row += ease((b - 0.83) / 0.17) * (0.16 - 0.37 * (2.0 * a - 1.0) ** 6)
        q = follow(sheet, row, col if side > 0 else 68.0 - col)
        edge = ease(np.minimum(a, 1.0 - a) / 0.19) * ease(np.minimum(b, 1.0 - b) / 0.063)
        height = 2.29 + 2.64 * edge + 1.32 * a + 0.99 * b
        points = q + height[:, :, None] * unit(q * [1.0, 0.0, 1.0])
        v = points.reshape(-1, 3)
        yield (
            v,
            grid(len(u), len(s) - 1)[:, ::-side],
            tex(x, 107.0, 57.0, 190.0, u, s),
            *bind.trunk(v),
        )


def cuffs(sleeves):
    step = np.array([0.0, 0.073, 0.25, 0.5, 0.77, 0.93, 1.0])
    s = np.r_[0.0, 0.018, 0.059, np.linspace(0.134, 0.875, 12), 0.939, 0.981, 1.0]
    a = s[None, :]
    b = step[:, None]
    for (v, *_), side, x in zip(sleeves, [1, -1], [1845.0, 1845.0]):
        sheet = v.reshape(30, 37, 3)
        col = -6.33 + 12.56 * a + 0.58 * (2.0 * b - 1.0) ** 4 * ease((0.33 - a) / 0.25)
        row = 21.36 + 1.58 * b + 0.18 * a + 0.016 * side
        p = follow(sheet, row, col % 36.0)
        phi = col * (np.pi / 18.0)
        out = np.stack([side * np.cos(phi), np.zeros_like(col), np.sin(phi)], axis=-1)
        bank = ease(np.minimum(b, 1.0 - b) / 0.21) * ease(np.minimum(a, 1.0 - a) / 0.064)
        h = 2.43 + 2.17 * bank + 0.58 * np.sin(9.31 * a + side * 0.72)
        q = (p + h[:, :, None] * out).reshape(-1, 3)
        texcoord = tex(x, 876.0 if side > 0 else 948.0, 169.0, 55.0, step, s)
        j = np.tile([7 if side > 0 else 16, 0, 0, 0], (len(q), 1))
        yield (
            q,
            grid(len(step), len(s) - 1)[:, ::-side],
            texcoord,
            j,
            np.tile([1.0, 0.0, 0.0, 0.0], (len(q), 1)),
        )


def epaulettes(panels):
    v = np.vstack([s for s, *_ in panels])
    t = np.vstack(
        [f + b for (_, f, *_), b in zip(panels, np.cumsum([0] + [len(p[0]) for p in panels[:-1]]))]
    )
    weights = np.concatenate(
        [np.sum(w * ((j == 6) | (j == 15)), axis=1) for p, f, u, j, w in panels]
    )
    projected = v[:, [0, 2, 1]] * [1.0, 1.0, -1.0]
    cells = projected[t]
    t = t[(cells[:, :, 2].min(1) < -1410.0) & (np.ptp(cells[:, :, 0], axis=1) > 0.01)]
    s = np.array([0.0, 0.06, 0.18, 0.38, 0.63, 0.84, 0.96, 1.0])
    u = np.array([0.0, 0.035, 0.129, 0.23, 0.35, 0.49, 0.64, 0.77, 0.91, 0.97, 1.0])
    a = s[None, :]
    b = u[:, None]
    x = 125.6 + 86.3 * b + 9.2 * (2.0 * a - 1.0) ** 4 * ease((0.19 - b) / 0.19)
    z = -32.6 + 40.71 * a + 5.43 * b
    height = 2.38 + 2.06 * ease(np.minimum(a, 1.0 - a) / 0.18) * ease(
        np.minimum(b, 1.0 - b) / 0.132
    )
    for side, x0 in [(1, 278.0), (-1, 855.0)]:
        points, vertices, bary = zip(
            *(
                insignia.seat(projected, t, side * i, j, support=True)
                for i, j in zip(x.ravel(), z.ravel())
            )
        )
        q = np.array(points)[:, [0, 2, 1]] * [1.0, -1.0, 1.0]
        q[:, 1] += height.ravel() + 0.42 * ease((b.ravel().repeat(len(s)) - 0.55) / 0.44)
        j = np.tile([2, 6 if side > 0 else 15, 0, 0], (len(q), 1))
        arm = (weights[np.array(vertices)] * bary).sum(1)
        w = np.c_[1.0 - arm, arm, np.zeros((len(q), 2))]
        yield q, grid(len(u), len(s) - 1)[:, ::-side], tex(x0, 109.0, 34.0, 97.0, u, s), j, w


def shirtcuffs():
    # Inside the heavy sleeve a lighter shirt shows at the wrist. Cut
    # higher at the base of the thumb and turn under the last few mm.
    a = np.linspace(0.0, 2.0 * np.pi, 19)[None, :]
    wrist = np.array(
        [
            35.0,
            36.0,
            40.0,
            41.0,
            42.0,
            41.0,
            37.8,
            35.0,
            33.0,
            32.0,
            33.7,
            38.0,
            39.0,
            41.0,
            42.0,
            41.0,
            38.0,
            36.0,
            35.0,
        ]
    )
    flare = np.array(
        [
            40.0,
            43.0,
            46.0,
            46.0,
            43.0,
            40.0,
            37.0,
            36.0,
            36.0,
            36.0,
            40.0,
            44.0,
            47.0,
            46.0,
            46.0,
            45.0,
            44.0,
            42.0,
            40.0,
        ]
    )
    for side, low in ((1, 918.0), (-1, 970.0)):
        start = np.array([983.0, 969.0, 962.6, 958.4, 956.0, 955.8, 958.8])[:, None]
        influence = ease((973.0 - start) / 17.0)
        thumb = ease((np.cos(a - 3.84) - 0.68) / 0.3)
        y = start + influence * (
            -1.4 * np.cos(a) + 1.46 * np.sin(a * 3.0 + side) + (7.0 + side) * thumb
        )
        e = ease((978.0 - start) / 20.0)
        r = (
            wrist
            + (flare - wrist) * e
            + np.array([0.0, 0.47, 0.76, 0.96, 0.69, -0.65, -1.68])[:, None]
        )
        x = 227.0 + r * np.cos(a)
        z = -32.0 + 2.5 * side + r * np.sin(a)
        q = np.stack([side * x, y, z], axis=-1)
        q[:, -1] = q[:, 0]
        v = q.reshape(-1, 3)
        j = np.tile([7 if side > 0 else 16, 0, 0, 0], (len(v), 1))
        from wraith.stitch import island

        yield (
            v,
            grid(len(q), 18)[:, ::-side],
            island(q, 1651.0, 1829.0, low, low + 38.0),
            j,
            np.tile([1.0, 0.0, 0.0, 0.0], (len(v), 1)),
        )
