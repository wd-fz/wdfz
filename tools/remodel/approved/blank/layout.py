"""Develop the blank face and two return surfaces, including the ears."""

import numpy as np
from meshutil import vertex_normals
from wraith import chart


def maps(v, t):
    normal = vertex_normals(v, t)
    parts = []
    for side, ids, p, f, target in chart.divide(v, t, len(v)):
        q = chart.planar(p, f, target, 0.0035)
        if chart.orient(q, f).min() <= 0.0:
            raise ValueError("X03 inverted portrait UV")
        rect = {
            0: (705.0, 9.0, 10.0, 987.0),
            1: (1015.0, 722.0, 9.0, 503.0),
            -1: (1015.0, 722.0, 521.0, 1015.0),
        }[side]
        uv = chart.fit(q, *rect) / 1024.0
        f += sum(len(item[0]) for item in parts)
        parts.append((p, f, uv, normal[ids]))
    return [np.vstack(arr) for arr in zip(*parts)]
