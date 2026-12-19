"""Broad canvas trainers under crumpled black tracksuit trousers."""

import numpy as np
from echo import step
from meshutil import vertex_normals, weld
from pupils.shape import bell, ease
from tutor import stance
from wraith import chart, oxford, stride

SPACING = 102.6
TURN = 0.107
LENGTH = 1.019


def shoes(p):
    step.shoes(p)
    v = p["POSITION"].astype(float) * 1000.0
    t = p["indices"].astype(int)
    x, y, z = v.T
    side = np.sign(x)
    # Recover the last before spreading the forefoot. Its existing
    # arch and heel bevel must clear the wall footing on both sides.
    dx = abs(x) - step.SPACING
    dy = z - 2.0
    c, s = np.cos(step.SPLAY), np.sin(step.SPLAY)
    w = (c * dx + s * dy) / 0.899
    h = (c * dy - s * dx) / step.LENGTH
    w *= 0.99 + 0.041 * bell(h, -124.0, 46.0)
    y += ease((y - 4.0) / 23.0) * (2.13 + 1.2 * bell(y, 21.0, 12.0))
    arch = ease((y - 16.0) / 14.0) * bell(h, -115.0, 19.0)
    y += arch * (0.52 * bell(h + 0.154 * w, -120.0, 5.0) - 0.36 * bell(h + 0.123 * w, -110.0, 3.87))
    h *= LENGTH
    x[:] = side * (SPACING + w * np.cos(TURN) - h * np.sin(TURN))
    z[:] = 7.0 + h * np.cos(TURN) + w * np.sin(TURN)
    # The four cloth laces flatten between the eyelets. Duplicate
    # vertices at their seams and end caps must follow the same cord.
    for half in v.reshape(2, -1, 3):
        lace = half[783:].reshape(4, 30, 3)
        row = lace[:, :18].reshape(4, 6, 3, 3)
        delta = row - row.mean(axis=2, keepdims=True)
        middle = np.array([0.0, 0.83, 1.0, 1.0, 0.83, 0.0])
        row += delta * middle[None, :, None, None] * np.array([0.37, 0.11, 0.37])
        lace[:, 18:24] = row[:, :, 0]
        lace[:, 24:27] = row[:, 0]
        lace[:, 27:30] = row[:, -1]
    q, f, b = weld(v, t, 0.0002)
    chart.install(p, v, t, p["TEXCOORD_0"].astype(float), vertex_normals(q, f)[b])
    p["JOINTS_0"], p["WEIGHTS_0"] = oxford.weights(v)


def pose(a):
    shoes(a.parts[2])
    clear = [1.04, 1.19, 1.1, 1.17, 1.05, 1.24, 1.31, 1.28, 0.49]
    stride.fit(a, 2, 909.2, 1.0, clear)
    stride.settle(a, 0.21, 0.57, 3.41)


def pants():
    from blank import worsted

    for side, (v, f, uv, j, w) in zip((1, -1), stance.slacks()):
        x, y, z = v.T
        seat = v[: 6 * 25].copy()
        low = ease((717.0 - y) / 527.0)
        flank = (abs(x) - 96.0) / 66.0
        bend = bell(y, 474.0, 128.0) * ease((734.0 - y) / 146.0)
        cuff = bell(y + 13.0 * flank, 154.0, 84.0)
        shin = bell(y, 293.0, 91.0)
        x += side * (low * 6.9 + flank * (2.41 * bend + 3.1 * cuff - 1.17 * shin))
        front = ease((-z + 4.0) / 58.0)
        folds = y + 22.13 * flank * side + 0.14 * z
        z -= front * (
            3.91 * cuff + 5.74 * bell(folds, 109.0, 12.0) - 3.11 * bell(folds, 132.0, 14.0)
        )
        z += front * 2.78 * bend * bell(flank, 0.22, 0.52)
        y -= low * 2.37 * bell(y, 130.0, 121.0)
        # A sloping fold caught by the vamp, with a second fold facing
        # the opposite way. Both die out at the turned-in bottom hem.
        skew = y + 0.31 * side * (abs(x) - 98.0) + 0.13 * z
        reverse = y - 0.19 * side * (abs(x) - 98.0) - 0.24 * z
        ridge = 7.14 * bell(skew, 161.0, 14.0) - 4.81 * bell(skew, 181.0, 11.0)
        ridge += 5.73 * bell(reverse, 134.0, 13.0) - 4.13 * bell(reverse, 147.0, 9.0)
        ridge *= ease((y - 105.0) / 29.0)
        gait = bell(y, 462.0, 98.0) * ease((z + 62.0) / 43.0)
        ridge += gait * (6.43 * bell(skew, 458.0, 17.0) - 4.3 * bell(reverse, 494.0, 24.0))
        x += side * flank * ridge
        z += ridge * (z - 2.0) / 84.0
        y += (
            bell(y, 161.0, 64.0)
            * ease((y - 88.0) / 35.0)
            * (5.92 * np.cos(flank * 3.1 + 0.31 * side) + 2.37 * np.sin(0.05 * z))
        )
        # The two outer breaks in the cloth use only a few rings.
        # Relax the radius, retaining the diagonal and the folded hem.
        stack = v.reshape(-1, 25, 3)
        band = stack[22:32, :24]
        uvw = band.copy()
        uvw[:, :, 0] -= side * 101.0
        uvw[:, :, 2] -= 2.0
        uvw[:, :, 1] = 0.0
        r = np.linalg.norm(uvw, axis=2)
        amount = np.array([0.0, 0.07, 0.11, 0.13, 0.16, 0.19, 0.21, 0.14, 0.06, 0.0])[:, None]
        offset = amount * (np.roll(r, 1, axis=0) + np.roll(r, -1, axis=0) - 2.0 * r)
        offset += 0.47 * amount * (np.roll(r, 1, axis=1) + np.roll(r, -1, axis=1) - 2.0 * r)
        band += uvw * (offset / r)[:, :, None]
        stack[22:32, -1] = band[:, 0]
        v[: len(seat)] = seat
        yield v, f, uv, *worsted.weights(v, side)
