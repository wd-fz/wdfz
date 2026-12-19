"""Whiskers unravel from actual hem samples. Millimetres in the rigid head frame."""

import numpy as np
from meshutil import vertex_normals
from pupils.shape import bvh, delivered, normal, self_hits, unit


def strand(point, length, drift, count, thickness, rng):
    axis = unit(point * np.array([1.0, 0.0, 1.0]) - [0.0, 0.0, 6.0])
    along = np.cross(axis, [0.0, 1.0, 0.0])
    t = np.linspace(0.0, 1.0, count)
    phase = rng.uniform(-np.pi, np.pi)
    l = length
    wobble = rng.uniform(0.58, 1.43)
    arch = t * (1.0 - t)
    push = t * rng.uniform(0.9, 3.4) + 0.30 * t * np.sin(10.0 * t + phase)
    push += min(l, 11.0) * 0.75 * arch
    sides = t * (drift + min(l * 0.40, 1.66) * np.sin(t * 14.0 + phase)) + arch * rng.uniform(
        -5.0, 6.0
    )
    h = l * (0.61 * t + 0.39 * t * t)
    h += 0.16 * l * t * (1.0 - t) * np.sin(t * 16.0 + phase)
    path = (
        point + np.outer(push + 0.118, axis) + np.outer(sides, along) - np.outer(h, [0.0, 1.0, 0.0])
    )
    forward = unit(np.gradient(path, axis=0))
    bitan = unit(np.cross(forward, axis))
    out = unit(np.cross(bitan, forward))
    psi = 0.43 * np.sin(7.0 * t * wobble + phase)
    width = thickness * (0.79 + 0.47 * np.sin(9.0 * t + phase) ** 2) * (1.0 - 0.86 * t)
    width[0] = min(width[0], 0.057)
    rib = width[:, None] * (np.cos(psi[:, None]) * bitan + np.sin(psi[:, None]) * out)
    v = np.stack([path - rib, path + 0.32 * width[:, None] * out, path + rib], axis=1)
    # Two rows of quads with a shallow ridge down the middle.
    k = np.arange(count * 3).reshape(count, 3)[:-1, :2].ravel()
    f = np.vstack([np.c_[k, k + 3, k + 1], np.c_[k + 3, k + 4, k + 1]])
    return delivered(v.reshape(-1, 3)), f


def fringe(v, t, panels):
    from mathutils import Vector

    rng = np.random.default_rng(11807)
    cloth = [bvh(q.reshape(-1, 3), f) for q, f in panels]
    shapes = [bvh(v, t), *cloth]
    verts = []
    faces = []
    # Loose lengths at tape ends. The final two very long fibres start
    # under the jaw and hang well outside the closed collar.
    roots = [
        (3, 1, 62, 23.0, -1.5, 13, 0.46),
        (3, 1, 74, 16.0, 4.9, 13, 0.37),
        (2, -2, 54, 20.0, -5.6, 10, 0.47),
        (2, -2, 56, 18.0, -4.0, 10, 0.34),
        (2, -2, 68, 12.0, 1.0, 8, 0.39),
        (2, 1, 54, 16.0, -5.0, 8, 0.49),
        (2, 1, 73, 13.0, 7.0, 8, 0.58),
        (2, 1, 82, 9.0, -3.0, 8, 0.39),
        (3, 1, 52, 11.0, -0.7, 8, 0.41),
        (3, 1, 68, 13.0, 1.0, 8, 0.35),
        (3, 1, 79, 8.0, 3.7, 8, 0.37),
        (0, 1, 51.0, 7.7, -1.5, 7, 0.44),
        (0, 1, 52.0, 9.4, 1.0, 7, 0.51),
        (0, 1, 57.3, 5.3, 2.31, 7, 0.59),
        (0, 1, 66.0, 4.5, -2.0, 6, 0.55),
        (0, 1, 69.0, 6.7, -1.0, 7, 0.51),
        (0, 1, 80.0, 11.2, 4.6, 7, 0.48),
        (0, 1, 81.0, 6.2, 4.0, 7, 0.51),
        (0, 1, 87.0, 4.3, 2.0, 7, 0.59),
        (4, 0, 8.0, 14.7, -5.0, 8, 0.53),
        (4, 0, 8.5, 21.0, -3.5, 9, 0.48),
        (4, 0, 26.0, 6.1, -1.1, 6, 0.5),
        (4, 0, 36.0, 9.2, 3.6, 7, 0.41),
        (2, 1, 74.0, 7.0, -3.0, 7, 0.48),
        (0, 1, 76, 9.0, 6.0, 8, 0.44),
        (0, 1, 59, 8.0, 4.7, 8, 0.39),
        (0, 1, 48, 9.0, -4.1, 8, 0.42),
        (1, 1, 61, 5.8, -4.9, 7, 0.39),
        (1, 1, 66, 7.0, -4.0, 7, 0.36),
    ]
    for _ in range(290):
        layer, edge = [(0, 1), (0, 1), (0, 1), (1, 1), (2, -2), (2, -2), (2, 1), (2, 1), (3, 1)][
            rng.integers(9)
        ]
        col = rng.uniform(36.0, 92.0)
        if rng.uniform() < 0.22:
            layer = int(rng.choice([4, 5]))
            edge = 0
            col = rng.uniform(2.0, panels[layer][0].shape[1] - 2.0)
        n = int(rng.choice([4, 4, 4, 4, 5, 6]))
        length = rng.uniform(2.5, 6.8) * (n / 5.0)
        roots.append(
            (layer, edge, col, length, rng.uniform(-3.8, 3.8), n, rng.uniform(0.179, 0.435))
        )
    size = 0
    for j, edge, x, length, slant, n, w in roots:
        if size + 3 * n > 1344:
            continue
        q = panels[j][0]
        for attempt in range(10 if n > 6 else 3):
            u = x + rng.uniform(-0.60, 0.60)
            col = int(np.floor(u))
            at = q[edge, col] + (u - col) * (q[edge, col + 1] - q[edge, col])
            ray = Vector((at[0], 0.0, at[2] - 6.0)).normalized()
            if any(
                body.ray_cast(Vector(at) + ray * 0.32, ray, 20.0)[0] is not None for body in cloth
            ):
                continue
            a, b = strand(at, length, slant, n, w, rng)
            if np.min((normal(a, b) * unit(vertex_normals(a, b)[b].mean(1))).sum(1)) < 0.41:
                continue
            tree = bvh(a, b)
            if any(tree.overlap(obj) for obj in shapes) or len(self_hits(a, b)):
                continue
            faces.append(b + size)
            verts.append(a)
            size += len(a)
            shapes.append(tree)
            break
    if size < 1240:
        raise ValueError("loose threads")
    return np.vstack(verts), np.vstack(faces)
