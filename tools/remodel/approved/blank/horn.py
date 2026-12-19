"""Five dark cardigan fasteners and two exposed buttons of the shirt."""

import numpy as np
from hollow import buttons

CENTERS = [(259.0, 283.0), (830.0, 283.0)]
RADIUS = 43.0


def pieces(items):
    for idx, (x, y) in enumerate(
        [
            (2.0, 1322.0),
            (3.5, 1246.0),
            (0.6, 1169.0),
            (-0.4, 1094.0),
            (3.3, 1035.0),
            (1.0, 1443.0),
            (0.5, 1399.0),
        ]
    ):
        thin = int(idx >= 5)
        r = 6.6 if thin else 10.91
        piece = items[3 if thin else 0]
        v, t, uv, j, w = buttons.stud(
            piece,
            np.array([x, y, 0.0]),
            [0.0, 1.0, 0.0],
            [0.0, 0.0, -1.0],
            r,
            12 if thin else 19,
            0.61 * idx,
            thin,
        )
        size = np.array([2048.0, 1024.0])
        st = (uv * size - buttons.HORN[thin]) / buttons.RADIUS
        uv = (CENTERS[thin] + st * RADIUS) / size
        yield v, t, uv, j, w


def fasten(a, items):
    from hollow.glaze import material
    from wraith import stitch

    stitch.join(a.parts[2], list(pieces(items)))
    material(a, 2).update(
        baseColorTexture={"index": 3}, baseColorFactor=[1.0, 1.0, 1.0, 1.0], roughnessFactor=0.508
    )


def inset(rgb):
    for k, (cx, cy) in enumerate(CENTERS):
        y, x = np.mgrid[-50:50, -50:50] + 0.5
        r = np.hypot(x, y)
        phi = np.arctan2(y, x)
        hole = np.hypot(abs(x) - 8.7, abs(y) - 8.7)
        lip = np.exp(-(((r - 33.0) / 2.91) ** 2))
        groove = np.exp(-(((r - 28.0) / 2.61) ** 2))
        fleck = np.sin(0.56 * r + 0.94 * np.cos(4.0 * phi)) + 0.71 * np.sin(x * 0.61 + y * 0.27)
        thread = np.exp(-(((abs(y + 0.16 * x) - 8.77) / 2.01) ** 2) - (x / 9.38) ** 8)
        val = 29.0 + k * 37.0 + 2.82 * fleck + 16.0 * lip - 13.0 * groove
        val -= np.exp(-((hole / 4.95) ** 4)) * (26.0 + 40.0 * k)
        val += 31.0 * thread
        rgb[int(cy) - 50 : int(cy) + 50, int(cx) - 50 : int(cx) + 50] = np.maximum(
            4.0, val[..., None]
        ) + [0.78, 0.86, 2.13]
