"""Scuffed lace-up shoes, broken trouser creases and a measured stride."""

import numpy as np
from blank import worsted
from pupils.shape import bell, ease
from wraith import oxford, stitch, stride

SPACING = 95.7
SPLAY = 0.123


def shoe(v):
    x, y, z = v.T
    side = np.sign(x)
    width = abs(x) - 130.0 + 0.105 * z - 1.83 * bell(z, -93.0, 31.0)
    vamp = ease((y - 13.0) / 37.0)
    toe = ease((-z - 83.0) / 58.0)
    y += vamp * (
        4.2 * toe
        - 1.84 * bell(z, -116.2 - 0.176 * width, 5.2)
        + 1.03 * bell(z, -106.0 + 0.073 * width, 4.86)
    )
    y -= 1.23 * bell(z, -9.0, 26.0) * bell(y, 24.0, 14.0) * ease(y / 12.0)
    x += side * toe * (0.057 * width - 1.21)
    z += toe * 2.17


def place(p):
    from meshutil import vertex_normals, weld
    from wraith import chart

    v = p["POSITION"].astype(float) * 1000.0
    x, y, z = v.T
    side = np.sign(x)
    # Both heels are close to the line of the hips. Rotate the forefeet
    # slightly outwards so the inner edges never cross during toe-off.
    u = abs(x) - 130.0
    h = z - 7.0
    x[:] = side * (SPACING + u * np.cos(SPLAY) - h * np.sin(SPLAY))
    z[:] = 7.0 + u * np.sin(SPLAY) + h * np.cos(SPLAY)
    t = p["indices"].astype(int)
    a, f, b = weld(v, t, 0.0002)
    chart.install(p, v, t, p["TEXCOORD_0"].astype(float), vertex_normals(a, f)[b])


def pose(a):
    oxford.install(a.parts[3], shoe)
    place(a.parts[3])
    offsets = [1.46, 1.08, 0.98, 1.06, 0.911, 1.12, 1.146, 1.13, 0.43]
    stride.fit(a, 3, 896.0, 1.0, offsets)
    stride.settle(a, 0.57, 0.82, 4.18)


def slacks():
    for side, u in [(1, 1102.0), (-1, 1376.0)]:
        q, t = worsted.cloth(side)
        worsted.ease_seam(q)
        seat = q[:6].copy()
        x, y, z = q.transpose(2, 0, 1)
        low = ease((713.0 - y) / 552.0)
        # One long crease from knee to cuff. The left leg has a
        # shorter diagonal fold on the reverse of the knee.
        x += side * (
            8.7 * low + 0.034 * (abs(x) - 93.0) * bell(y, 410.0, 188.0) * ease((730.0 - y) / 97.0)
        )
        drop = bell(y, 395.0, 131.0) * ease((-z - 22.0) / 53.0)
        ridge = abs(x) - 94.0 + 0.083 * (y - 439.0) + 4.39 * side
        z -= drop * (4.34 * bell(ridge, 0.0, 14.0) - 2.36 * bell(ridge, -22.6, 13.7))
        z += (
            ease((730.0 - y) / 83.0)
            * ease((z - 26.0) / 34.0)
            * bell(y, 467.0 + 0.26 * ridge, 23.0)
            * (3.94 + 1.27 * side)
        )
        y += low * bell(y, 138.0, 71.0) * 3.27 * np.cos(0.053 * x + side)
        # Crumpled cuff on the instep. Turn the deeper folds away
        # from the ankle joint and soften them above the shin.
        axis = (side * x - 92.0) / 72.0
        front = ease((-z + 14.0) / 68.0)
        bend = y - 28.4 * axis * side - 13.51 * side + z * 0.13
        lower = y + 22.62 * axis * side + 21.2 * side
        welt = bell(bend, 133.0, 17.1) - 0.67 * bell(bend, 158.0, 17.5)
        tug = (
            bell(lower, 200.0, 17.0)
            - 0.46 * bell(lower, 224.0, 17.0)
            + 0.62 * bell(lower, 262.0, 17.0)
        )
        bunch = (welt + (0.64 + 0.17 * side) * tug) * ease((y - 96.0) / 35.0)
        z -= front * (bunch * 11.15 + 3.81 * bell(y, 140.0, 54.0))
        x += side * axis * (3.47 * bunch + 2.46 * bell(y, 326.0, 107.0))
        y += front * (bunch * 3.21 - 4.81 * bell(y, 150.0, 47.0))
        # Preserve exact zeros at the joined rise. Even the tail of
        # a wrinkle can switch the leg selected for a hip influence.
        q[:6] = seat
        q[:, -1] = q[:, 0]
        v = q.reshape(-1, 3)
        yield v, t, stitch.island(q, u, u + 260.0, 502.0, 1016.0), *worsted.weights(v, side)
