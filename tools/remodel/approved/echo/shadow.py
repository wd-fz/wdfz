"""Soft visibility under the gathered hair. One bake, no alpha or shadow passes."""

import numpy as np
from pupils.shape import bvh, unit


def shade(v, n, hair):
    from mathutils import Vector

    vertices = []
    faces = []
    for q, t, *_ in hair:
        faces.append(t + sum(map(len, vertices)))
        vertices.append(q)
    tree = bvh(np.vstack(vertices), np.vstack(faces))
    k = np.arange(0.5, 128.0)
    r = np.sqrt(k / len(k))
    theta = k * 2.399963
    offset = np.c_[r * np.sin(theta), r * np.cos(theta), np.sqrt(1.0 - r * r)]
    rays = [Vector(u) for u in offset]
    light = [Vector(u) for u in unit(offset[:96] * [1.04, 0.68, 0.72] + [0.0, 0.84, -1.19])]
    occ = np.zeros(len(v))
    for i, (origin, normal) in enumerate(zip(v, n)):
        if origin[1] < -74.0 or origin[2] > 79.0:
            continue
        p = Vector(origin) + 0.11 * Vector(normal)
        rot = Vector(normal).to_track_quat("Z", "Y")
        sky = 0.0
        for d in rays:
            h = tree.ray_cast(p, rot @ d, 52.0)[-1]
            if h is not None:
                sky += 1.0 - h / 52.0
        direct = 0.0
        if origin[2] < -4.0:
            for d in light:
                h = tree.ray_cast(p, d, 89.0)[-1]
                if h is not None:
                    direct += (1.0 - h / 89.0) ** 0.53
        occ[i] = 0.92 * sky / len(rays) + 0.77 * direct / len(light)
    return np.clip(occ, 0.0, 1.0)
