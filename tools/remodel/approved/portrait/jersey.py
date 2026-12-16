"""R03. Keep the raglan piping, cuff and cover stitch on the garment
through UV cuts. All distances below are measured on the rest shape.
"""

import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.sparse.csgraph import dijkstra

from finish_mesh import bell, ease
from meshutil import adjacency, vertex_normals

from .condition import constrain
from .crew import boundaries
from .sportswear import panels, surface


def tracks(v, t):
    e = boundaries(t)
    M = adjacency(t, len(v)).tocsr()
    i, j = M.nonzero()
    M.data[:] = np.linalg.norm(v[i] - v[j], axis=1)
    y = v[e, 1]
    return tuple(
        dijkstra(M, indices=E, min_only=True)
        for E in (e[(y > 1080.0) & (y < 1295.0)], e[y > 1370.0], e[y < 1030.0])
    )


def cut(a):
    # Add ease on the outside of the short sleeve. The underarm must
    # stay clear of the folds of the torso even at full shoulder flexion.
    _, p, m, b, v, t, w = next(panels(a))
    h, g, k = tracks(v, t)
    x, y, z = v.T
    r = abs(x)
    q = v.copy()
    ramp = ease((97.0 - h) / 80.0) * ease((r - 142.0) / 31.0)
    outboard = ease((r - 171.0) / 29.0)
    u = ease((r - 153.0) / 36.0)
    q[:, 0] += ramp * (outboard * 11.0 + 0.05 * (r - 175.0) * u) * np.sign(x)
    q[:, 1] += ramp * u * np.where(x > 0.0, 3.45, -7.1)
    q[:, 2] += ramp * (z + np.where(x > 0.0, 13.0, 40.0)) * 0.085
    constrain(v, t, q, min_cos=0.13, min_area=0.08, verbose=False)
    p["POSITION"][m] = q[b] * 0.001
    surface(p, m, vertex_normals(q, t)[b], ease(ramp[b] * 2.0))


# The stripe follows two different paths on the front and back panels.
Y = [
    1165.0,
    1190.0,
    1210.0,
    1230.0,
    1260.0,
    1290.0,
    1320.0,
    1350.0,
    1370.0,
    1390.0,
    1405.0,
    1420.0,
    1440.0,
    1456.0,
]
FRONT = PchipInterpolator(
    Y, [199.0, 196.0, 193.0, 189.0, 183.0, 177.0, 171.0, 156.0, 139.0, 108.0, 84.0, 61.0, 42.0, 23.0]
)
BACK = PchipInterpolator(
    Y, [202.0, 199.0, 196.0, 192.0, 186.0, 180.0, 175.0, 160.0, 145.0, 121.0, 102.0, 82.0, 66.0, 36.0]
)


def paint(P, src, normal):
    keep = abs(P[:, 3] - 1.0) < 0.5
    rgb = src[keep]
    x, y, z, _, cuff, collar, hem, nx, ny, nz = P[keep, :10].T
    side = np.sign(x)
    a = abs(x)
    level = ease((1426.0 - y) / 128.0)
    panel = z - (0.096 * x - 24.0) * level
    rear = panel > 0.0
    cut = np.clip(y, Y[0], Y[-1])
    line = np.where(rear, BACK(cut), FRONT(cut))
    grad = np.where(rear, BACK(cut, 1), FRONT(cut, 1))
    local = a - line
    tangent = np.sqrt(np.maximum(0.52, 1.0 + grad**2 - (side * nx - grad * ny) ** 2))
    distance = local / tangent
    arch = ease((y - 1120.0) / 42.0) * ease((a - 38.0) / 20.0) * ease((np.abs(panel) - 8.0) / 12.0)
    stripe = ease((2.49 - abs(distance)) / 1.63) * arch
    edge = bell(abs(distance), 2.44, 0.94) * arch
    rib = ease((21.0 - collar) / 12.0)
    seam = bell(collar, 6.5, 0.92)
    bottom = np.minimum(cuff, hem)
    inside = bell(bottom, 15.0, 1.35) + 0.53 * bell(bottom, 12.8, 0.74)
    roll = bell(bottom, 2.0, 3.4) * 0.86 + bell(bottom, 17.0, 2.2)
    seed = 2.37 * x - 1.74 * y + 1.423 * z
    grain = (
        np.cos(seed + 0.48 * np.sin(y * 1.49))
        + np.sin(seed * 0.69 + 0.46 * y + 2.74 * z)
        + 0.81 * np.sin(y * 2.51 + 0.67 * z + 0.15 * np.sin(x * 0.77))
    )
    sleeve = ease((145.0 - cuff) / 67.0)
    shoulder = ease((y - 1280.0) / 96.0)
    flank = ease((a - 84.0) / 46.0) * ease((112.0 - np.abs(panel)) / 73.0) * ease((y - 907.0) / 111.0)
    blend = np.maximum.reduce(
        [sleeve, shoulder, flank, ease((54.0 - collar) / 23.0), ease((29.0 - hem) / 15.0)]
    )
    if normal:
        a = 3.3 * grain + 1.52 * np.sin(0.79 * y + 0.68 * z)
        b = 4.5 * np.cos(2.63 * y + 0.71 * z + 1.47 * x) + np.sin(0.73 * y + 0.44 * z)
        a += 4.21 * edge * np.sign(distance)
        b += 5.7 * inside * np.sin(bottom * 1.1) + 3.85 * seam
        ripple = np.c_[128.0 + a, 128.0 + b, 254.94 - 0.0027 * (a * a + b * b)]
        rgb += (ripple - rgb) * (0.317 + 0.56 * blend)[:, None]
    else:
        # Recover the broad soft folds. Limit the highlights baked into
        # the old stripe and the dark armpit at the atlas boundary.
        fit = 101.0 + 0.009 * (y - 1100.0) + 7.1 * ease((y - 1340.0) / 75.0)
        fit -= 12.5 * ease((150.0 - a) / 41.0) * ease((y - 1101.0) / 68.0) * ease((1346.0 - y) / 74.0)
        fit += 2.51 * np.sin(0.052 * z + 0.0062 * x) + 1.69 * np.cos(0.063 * x + 0.021 * y + 0.011 * z)
        fit -= 6.31 * (1.0 - np.abs(nz)) * ease((152.0 - a) / 40.0)
        fold = np.clip(rgb[:, 0] - fit, -29.0, 31.0)
        fit -= 11.8 * flank * ease((172.0 - a) / 48.0)
        sleevecrease = np.cos(0.12 * x + 0.019 * y + 0.087 * z + 0.64 * np.sin(y * 0.054))
        fit += fold * (0.395 - 0.32 * ease((rgb[:, 1] - 84.0) / 29.0)) + sleeve * 3.63 * sleevecrease
        dye = fit[:, None] * np.array([1.0, 0.41, 0.464])
        clean = rgb * np.array([0.947, 0.871, 0.886]) + np.array([3.7, 0.33, 0.83])
        cloth = clean + (dye - clean) * (0.18 + 0.82 * blend)[:, None]
        thread = inside * (7.15 + 2.86 * np.sin(0.92 * x + 0.94 * z + 0.81 * y)) - 3.95 * roll
        thread += seam * (5.92 + 3.26 * np.cos(0.97 * x + 0.83 * y + 1.75 * z))
        thread += 1.25 * grain - 6.75 * rib - 3.2 * edge - 8.42 * bell(collar, 0.46, 2.4)
        cloth += thread[:, None]
        binding = (
            np.array([201.0, 181.0, 158.0]) + (2.1 * grain + 0.34 * (fit - 107.0) - 9.4 * edge)[:, None]
        )
        rgb = cloth + stripe[:, None] * (binding - cloth)
    src[keep] = rgb
    from . import trainers

    return trainers.apply(P, src, normal)


def tailor(a):
    from .garment import bake

    _, p, reg, back, v, t, w = next(panels(a))
    from . import trainers

    fields = trainers.fields(p, a)
    fields[reg, :7] = np.column_stack([np.ones(len(v)), *tracks(v, t), vertex_normals(v, t)])[back]
    for normal in [False, True]:
        bake(a, p, fields, paint, normal)
