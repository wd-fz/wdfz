"""Loose, curved pieces hanging in front of the eyebrows and one cheek."""

import numpy as np
from meshutil import vertex_normals
from pupils.shape import bvh, delivered, ease, normal, self_hits, unit
from scipy.interpolate import CubicSpline
from scipy.ndimage import gaussian_filter1d
from wraith import locks

# width followed by measured points from the crown outward. The side over
# the exposed teeth has a pair of much longer, heavier strands.
FORE = [
    (1.23, (4, 121, -90), (9, 99, -102), (17, 80, -107), (20, 67, -109), (21, 52, -110)),
    (1.96, (4, 124, -89), (16, 100, -102), (26, 78, -106), (29, 65, -108), (29, 53, -106)),
    (2.53, (4, 119, -94), (21, 98, -102), (31, 80, -99), (34, 63, -101), (32, 44, -103)),
    (3.46, (7, 133, -83), (26, 109, -97), (38, 87, -97), (43, 64, -97), (44, 34, -98)),
    (3.87, (16, 137, -77), (40, 110, -91), (51, 77, -86), (51, 43, -91), (48, 16, -92)),
    (
        3.81,
        (20, 131, -77),
        (49, 104, -89),
        (58, 79, -76),
        (56, 51, -79),
        (56, 22, -80),
        (54, 1, -81),
    ),
    (
        2.82,
        (30, 119, -85),
        (49, 91, -90),
        (59, 63, -84),
        (62, 35, -80),
        (60, 16, -79),
        (56, 6, -82),
    ),
    (2.93, (37, 117, -77), (57, 97, -73), (65, 69, -67), (65, 46, -64), (64, 22, -64)),
    (
        3.64,
        (46, 112, -73),
        (62, 88, -69),
        (73, 54, -47),
        (71, 25, -49),
        (65, 1, -49),
        (57, -19, -47),
    ),
    (2.65, (51, 100, -67), (67, 79, -60), (76, 54, -45), (75, 28, -43), (69, 3, -45)),
    (2.71, (62, 91, -44), (73, 67, -29), (78, 36, -24), (77, 9, -17), (67, -17, -28)),
    (2.28, (64, 89, -47), (75, 56, -38), (83, 23, -37), (85, -6, -43), (81, -40, -31)),
    (1.87, (-2, 115, -94), (-13, 100, -101), (-20, 75, -110), (-19, 57, -116), (-22, 41, -116)),
    (2.36, (-3, 124, -85), (-19, 102, -99), (-25, 83, -108), (-26, 61, -110), (-26, 38, -114)),
    (
        2.61,
        (-6, 128, -83),
        (-25, 101, -101),
        (-33, 75, -104),
        (-34, 50, -110),
        (-30, 20, -115),
        (-26, 3, -116),
    ),
    (
        3.29,
        (-6, 123, -88),
        (-27, 98, -102),
        (-36, 72, -107),
        (-39, 39, -109),
        (-35, 10, -114),
        (-26, -23, -118),
    ),
    (
        3.62,
        (-17, 129, -82),
        (-35, 104, -94),
        (-42, 80, -101),
        (-42, 54, -107),
        (-43, 17, -107),
        (-34, -22, -116),
        (-23, -49, -123),
    ),
    (
        2.97,
        (-17, 127, -82),
        (-35, 98, -102),
        (-46, 74, -98),
        (-47, 40, -99),
        (-45, 6, -103),
        (-39, -21, -108),
    ),
    (
        3.61,
        (-25, 132, -82),
        (-43, 108, -91),
        (-54, 71, -87),
        (-54, 36, -91),
        (-49, -3, -94),
        (-42, -23, -96),
    ),
    (
        3.41,
        (-31, 124, -86),
        (-51, 99, -86),
        (-63, 68, -77),
        (-65, 32, -82),
        (-58, -3, -87),
        (-54, -16, -87),
    ),
    (3.29, (-39, 110, -81), (-63, 83, -69), (-67, 48, -65), (-65, 23, -73), (-57, -5, -79)),
    (
        3.51,
        (-43, 117, -69),
        (-65, 84, -61),
        (-75, 52, -47),
        (-77, 16, -49),
        (-69, -9, -58),
        (-63, -27, -63),
    ),
    (3.39, (-49, 108, -56), (-71, 73, -41), (-80, 41, -38), (-79, 18, -34), (-76, -14, -29)),
    (
        2.73,
        (-63, 88, -46),
        (-75, 69, -34),
        (-83, 36, -27),
        (-85, 15, -29),
        (-81, -31, -41),
        (-70, -57, -38),
    ),
    (2.94, (-71, 84, -21), (-79, 58, -12), (-86, 22, -12), (-89, -7, -17), (-85, -36, -34)),
    (2.88, (64, 88, -22), (78, 68, -11), (84, 41, -10), (88, 19, -17), (87, -8, -7)),
    (2.66, (55, 123, -50), (77, 83, -39), (82, 38, -36), (84, 19, -46), (81, -16, -47)),
    (2.34, (-41, 99, -83), (-59, 67, -74), (-64, 26, -75), (-59, -7, -87), (-47, -39, -96)),
]
LOOSE = [
    (1.63, (4, 114, -90), (13, 91, -102), (10, 73, -110), (14, 41, -116), (9, 18, -121)),
    (2.21, (-3, 119, -93), (-11, 89, -102), (-14, 66, -111), (-11, 37, -121), (-5, -3, -129)),
    (2.64, (-59, 90, -50), (-76, 69, -67), (-88, 19, -54), (-90, -17, -38), (-82, -52, -34)),
    (1.67, (44, 82, -74), (45, 43, -103), (42, 11, -105), (32, -27, -111)),
    (1.82, (51, 114, -69), (73, 92, -57), (78, 49, -44), (87, 16, -43), (91, -29, -55)),
    (
        1.73,
        (-37, 108, -74),
        (-54, 67, -89),
        (-56, 41, -92),
        (-57, 9, -93),
        (-49, -39, -107),
        (-32, -66, -122),
    ),
]
STYLES = [(24, 12, 4, 0.74, 2.4), (26, 10, 4, 0.283, 5.2), (56, 10, 3, 0.081, 8.7)]


def sweep(path, t, w, rng):
    knots = np.array(path, dtype=float)
    d = np.r_[0.0, np.linalg.norm(np.diff(knots, axis=0), axis=1).cumsum()]
    p = CubicSpline(d / d[-1], knots, bc_type="natural")(t)
    p += (rng.uniform(-w, w, (2, 3)).T @ [1.0 - t, t]).T
    phi = rng.uniform(-3.14, 3.14)
    p[:, 0] += np.sin(10.0 * t + phi) * rng.uniform(0.21, 2.37)
    p[:, 1] += rng.uniform(-14.0, 9.0) * ease((t - 0.37) / 0.63)
    p[:, 2] += np.cos(13.0 * t + phi) * rng.uniform(0.53, 1.8)
    return p


def strand(guide, style, rng, mesh, iteration):
    _count, n, m, size, wiggle = style
    width, *path = guide
    t = np.linspace(0.0, 1.0, n)
    p = sweep(path, t, wiggle + 0.49 * iteration, rng)
    hit = locks.trace(p, mesh)
    if hit is None:
        return
    rho, floor, axis = hit
    thick = width * size * rng.uniform(0.84, 1.09)
    r = thick * (0.1 + 0.94 * ease(t / 0.26)) * (1.0 - 0.97 * t**1.68)
    r[0] = min(r[0], 0.12)
    r = np.maximum(r, 0.035)
    depth = np.maximum(0.031, r * rng.uniform(0.41, 0.69))
    bias = ease(t / 0.27) * rng.uniform(0.14, 7.4)
    raw = np.maximum(rho + bias, floor + depth + 1.79)
    radius = gaussian_filter1d(raw, 0.93, mode="nearest")
    radius[1:-1] = np.maximum(radius[1:-1], floor[1:-1] + depth[1:-1] + 1.41)
    radius[0] = floor[0] + depth[0] + 0.18
    q = locks.C + radius[:, None] * axis
    q[:, 1] += 17.2 * ease((-q[:, 1] - 28.0) / 53.0)
    yaw = np.sin(t * 6.0 + rng.uniform(-3.14, 3.14)) * rng.uniform(0.098, 0.4)
    u, v = locks.frame(q, axis, yaw)
    phi = 2.0 * np.pi * np.arange(m) / m
    sections = q[:, None, :] + (u * r[:, None])[:, None, :] * np.cos(phi)[None, :, None]
    sections += (v * depth[:, None])[:, None, :] * np.sin(phi)[None, :, None]
    return delivered(sections.reshape(-1, 3)), locks.tube(n, m)


def sweep_bangs(top, v, t, panels, fore=FORE, loose=LOOSE):
    cap = bvh(*top[:2])
    skin = bvh(v, t)
    rng = np.random.default_rng(90411)
    blocks = [cap, skin] + [bvh(*panel) for panel in panels]
    groups = []
    for layer, style in enumerate(STYLES):
        vs = []
        fs = []
        paths = fore if layer == 0 else loose + fore
        order = np.arange(len(paths))
        if layer == 2:
            order = np.r_[order, rng.permutation(order), rng.permutation(order)]
        for i in order:
            if len(vs) == style[0]:
                break
            for j in range(18):
                data = strand(paths[i], style, rng, [cap, skin], j)
                if data is None:
                    continue
                q, f = data
                obj = bvh(q, f)
                margin = locks.clearance(q, f, style[2])
                if any(m.overlap(obj) or m.overlap(margin) for m in blocks):
                    continue
                if (normal(q, f) * unit(vertex_normals(q, f)[f].mean(1))).sum(1).min() < 0.17:
                    continue
                if len(self_hits(q, f)):
                    continue
                blocks.append(obj)
                fs.append(f + sum(map(len, vs)))
                vs.append(q)
                break
        if len(vs) < style[0]:
            raise ValueError(("bangs", layer, len(vs)))
        groups.append((np.vstack(vs), np.vstack(fs)))
    return groups
