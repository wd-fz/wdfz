"""Paired fans from a part at the crown to the hair tie at the occiput."""

import numpy as np
from pupils.shape import bell, bvh, delivered, ease, normal, unit
from scipy.interpolate import CubicSpline
from scipy.ndimage import gaussian_filter
from wraith.linen import grid

# Each line starts at the part or the hairline. Cross-sections run
# down and back, with a separate return right behind each earlobe.
FAN = np.array(
    [
        [(0, 140, 61), (0, 129, 79), (0, 114, 92), (0, 97, 105), (0, 78, 111), (0, 60, 114)],
        [(0, 152, 35), (12, 145, 62), (17, 127, 86), (15, 105, 102), (11, 82, 110), (6, 60, 114)],
        [(0, 156, 0), (21, 160, 45), (32, 140, 77), (29, 114, 96), (23, 87, 107), (11, 58, 114)],
        [(0, 151, -27), (31, 166, 13), (47, 147, 62), (47, 119, 88), (35, 88, 100), (15, 55, 113)],
        [(0, 144, -46), (37, 161, -14), (60, 145, 39), (62, 119, 74), (46, 87, 95), (19, 52, 112)],
        [(0, 130, -69), (39, 151, -42), (65, 139, 14), (73, 115, 58), (56, 85, 89), (21, 49, 112)],
        [(0, 115, -83), (40, 137, -65), (68, 130, -7), (79, 105, 42), (61, 79, 83), (22, 46, 112)],
        [(0, 95, -92), (39, 121, -77), (72, 118, -34), (84, 98, 24), (66, 74, 76), (22, 43, 112)],
        [(19, 94, -91), (47, 108, -71), (74, 105, -39), (86, 90, 16), (69, 68, 72), (22, 40, 111)],
        [(37, 85, -83), (57, 97, -63), (77, 95, -31), (85, 80, 22), (68, 61, 75), (21, 37, 111)],
        [(52, 75, -65), (66, 82, -54), (79, 84, -23), (84, 73, 17), (67, 55, 75), (20, 34, 110)],
        [(62, 59, -44), (72, 69, -33), (79, 73, -9), (82, 63, 23), (64, 49, 75), (19, 31, 110)],
        [(66, 51, -31), (74, 60, -17), (78, 63, 8), (77, 55, 38), (59, 43, 77), (17, 28, 109)],
        [(69, 50, -17), (74, 55, 2), (76, 54, 26), (69, 46, 51), (51, 36, 84), (15, 25, 108)],
        [(71, 49, 4), (74, 51, 23), (72, 47, 44), (64, 38, 65), (47, 33, 87), (13, 23, 107)],
        [(69, 39, 27), (70, 41, 44), (65, 35, 59), (56, 31, 75), (41, 28, 90), (11, 22, 106)],
        [(63, 19, 38), (64, 23, 54), (58, 24, 67), (47, 25, 80), (34, 24, 94), (9, 21, 105)],
        [(54, 2, 42), (53, 9, 59), (47, 14, 74), (38, 16, 86), (27, 19, 95), (6, 20, 105)],
        [(36, -13, 55), (33, -3, 68), (29, 6, 79), (24, 11, 87), (16, 15, 96), (3, 20, 105)],
        [(0, -21, 66), (0, -9, 72), (0, 1, 82), (0, 8, 89), (0, 14, 97), (0, 20, 105)],
    ],
    float,
)

ROWS = 39
COLS = 31
CENTER = np.array([0.0, 56.0, 5.0])


def form(side):
    u = np.linspace(0.0, 1.0, COLS)
    w = np.linspace(0.0, 19.0, ROWS)
    p = CubicSpline(np.arange(20.0), FAN, bc_type="natural")(w)
    v = CubicSpline(np.linspace(0.0, 1.0, 6), p, axis=1, bc_type="natural")(u)
    s, d = np.meshgrid(u, w)
    x, y, z = v.transpose(2, 0, 1)
    outer = ease(x / 13.0)
    x[:, 0][w <= 7.0] = 0.0
    x[0] = 0.0
    x[-1] = 0.0
    x *= side
    x += (
        ease((6.9 - d) / 4.0) * (1.4 * np.sin(z * 0.052) + 0.71 * np.cos(z * 0.113)) * (1.0 - outer)
    )
    ruffle = 2.46 * np.sin(2.48 * d + 4.0 * s + side * 0.91) + 0.98 * np.sin(
        4.0 * d - 6.77 * s - 1.21 * side
    )
    crown = bell(y, 142.0, 28.0) * bell(z, -55.0, 45.0)
    rise = 3.11 * side * crown + 1.78 * np.cos(0.05 * z + 0.07 * x)
    lift = outer * ease((1.0 - s) / 0.21) * (0.73 * ruffle + rise)
    v += lift[..., None] * unit(v - CENTER)
    return v


def support(v, m):
    from mathutils import Vector

    q = v.reshape(-1, 3)
    axis = unit(q - CENTER)
    depth = np.linalg.norm(q - CENTER, axis=1)
    radius = []
    for i, d in enumerate(axis):
        p = Vector(d)
        h = m.ray_cast(Vector(CENTER) + p * 175.0, -p, 175.0)[-1]
        if h is None:
            raise ValueError(("crown", i))
        radius.append(175.0 - h)
    gap = (depth - radius).reshape(ROWS, COLS)
    ideal = np.maximum(0.0, 2.11 - gap)
    w = gaussian_filter(ideal, (0.75, 1.13))
    delta = np.maximum(ideal, w * 0.95).ravel()
    return delivered(q + axis * delta[:, None])


def bonnet(v, t):
    m = bvh(v, t)
    panels = []
    faces = []
    uv = []
    for j, side in enumerate([-1.0, 1.0]):
        h = support(form(side), m)
        if j:
            ids = np.unique(np.r_[0:COLS, 0 : 15 * COLS : COLS, (ROWS - 1) * COLS : ROWS * COLS])
            panels[0][ids] = h[ids] = (panels[0][ids] + h[ids]) * 0.5
        f = grid(ROWS, COLS - 1)
        f[:2] = [[0, COLS, COLS + 1], [0, COLS + 1, 1]]
        if np.mean(np.sum(normal(h, f) * (h[f].mean(1) - CENTER), axis=1)) < 0.0:
            f = f[:, ::-1]
        faces.append(f + len(h) * j)
        panels.append(h)
        s, r = np.meshgrid(np.linspace(0.0, 1.0, COLS), np.linspace(0.0, 1.0, ROWS))
        uv.append(np.c_[s.ravel(), r.ravel()])
    return fasten(return_edge(v, t, (np.vstack(panels), np.vstack(faces), np.vstack(uv))))


def return_edge(v, t, top):
    from wraith.scalp import horizontal

    b = bvh(v, t)
    q, f, uv = top
    m = 12
    w = 9
    rows = np.arange(m)
    s = np.arange(1, w + 1) / w
    for j, side in enumerate([-1.0, 1.0]):
        base = (j * ROWS + rows + 14) * COLS
        x0, y0, z0 = q[base].T
        phi = np.arctan2(side * x0, 6.0 - z0)
        y1 = np.array([87.0, 83.0, 78.0, 77.0, 70.0, 65.0, 58.0, 51.0, 44.0, 38.0, 32.0, 31.0])
        y1 += np.cos(rows * 2.61 + 0.44 * side) * 2.1 + side * bell(rows, 3.0, 2.4) * 2.2
        h = y0[:, None] + s * (y1 - y0)[:, None]
        # Turn each root away from the part and flatten it against the hairline.
        angle = phi[:, None] + s * (0.017 + 0.028 * ease(rows / 3.0))[:, None]
        angle += 0.047 * s * bell(rows, 5.6, 2.8)[:, None]
        a = side * angle
        dist = horizontal(b, a, h)
        r0 = np.hypot(x0, 6.0 - z0)
        want = (r0[:, None] - dist[:, :1]) * (1.0 - s)
        r = dist + 1.22 + np.maximum(0.0, want - 1.0)
        r += bell(s, 0.45, 0.31) * (1.0 + 1.37 * np.sin(2.8 * rows[:, None] + s + 0.47 * side))
        r = np.maximum(r, dist + 1.29)
        p = delivered(np.stack([np.sin(a) * r, h, 6.0 - np.cos(a) * r], axis=-1).reshape(-1, 3))
        idx = np.c_[base, np.arange(m * w).reshape(m, w) + len(q)]
        g = idx.ravel()[grid(m, w)]
        if j == 0:
            g = g[:, ::-1]
        q = np.vstack([q, p])
        if np.mean(np.sum(normal(q, g) * (q[g].mean(1) - CENTER), axis=1)) < 0.0:
            g = g[:, ::-1]
        f = np.vstack([f, g])
        root = np.stack(np.meshgrid(-s * 0.133, (rows + 14) / (ROWS - 1.0)), axis=-1).reshape(-1, 2)
        uv = np.vstack([uv, root])
    return q, f, uv


HINGE = np.array([0.0, 39.0, 113.0])


def fasten(top):
    """Round off the gathered hair inside the band at the root of the tail."""
    q, f, uv = top
    # Taper to a spherical button. The tip is free to swing on the
    # outside of this same sphere without detaching from the tie.
    for j, side in enumerate([-1.0, 1.0]):
        ids = (np.arange(ROWS) + ROWS * j) * COLS + COLS - 1
        a = np.linspace(0.0, np.pi, ROWS)
        unit = np.c_[side * np.sin(a), np.cos(a), np.zeros(ROWS)]
        edges = [ids]
        for width, z in [(17.13, 119.93), (12.51, 126.54), (6.43, 130.41)]:
            edge = HINGE + unit * width
            edge[:, 2] = z
            # Pin endpoints exactly after float32 serialization.
            edge[[0, -1], 0] = 0.0
            edges.append(len(q) + np.arange(ROWS))
            q = np.vstack([q, edge])
            uv = np.vstack([uv, np.c_[np.full(ROWS, 1.0 + 0.005 * (z - 114.0)), a / np.pi]])
        tris = np.array(edges).ravel()[grid(4, ROWS - 1)]
        last = edges[-1]
        fan = np.c_[last[:-1], last[1:], np.full(ROWS - 1, len(q))]
        uv = np.vstack([uv, [1.092, 0.5]])
        q = np.vstack([q, [0.0, 39.0, 131.5]])
        for g in [tris, fan]:
            if np.median(normal(q, g)[:, 2]) < 0.0:
                g = g[:, ::-1]
            f = np.vstack([f, g])
    return delivered(q), f, uv
