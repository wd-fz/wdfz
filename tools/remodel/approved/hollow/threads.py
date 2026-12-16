"""Distribute short warp threads along the split twill and turned hem."""

import numpy as np
from pupils.shape import bvh, unit
from wraith import warp


def attach_points(a, sel, pins):
    # Every free strand follows a specific vertex of the skinning mesh.
    edges = [pins[:, 0], pins[:, 1], 54 * 69 + np.arange(45, 59)]
    ids = [np.searchsorted(sel, edge) for edge in edges]
    if any(np.any(sel[idx] != edge) for idx, edge in zip(ids, edges)):
        raise ValueError("undrawn seam")
    return warp.motion(a, ids, edges, (1, 3, 4))


def fray(d, length_scale=1.0):
    rng = np.random.default_rng(9972)
    frames = d["frames"]
    trees = [[bvh(p, d["obstacles"])] for p in frames]
    v = []
    f = []
    pins = []
    for k in range(38):
        if len(pins) >= 150:
            break
        layer = 2 if k > 10 and k % 3 == 0 else k % 2
        start, end = d["breaks"][layer : layer + 2]
        steps = min(8 if k < 3 else 6 if k < 8 else 4, (156 - len(pins)) // 2)
        if steps < 4:
            break
        for iteration in range(23):
            j = rng.integers(start, end)
            pin = d["pins"][j]
            if pin in pins:
                continue
            axis = d["outward"][j].astype(float)
            align = (
                np.array([-0.94, 0.06, (-1.0) ** (layer + 1) * 0.49])
                if layer < 2
                else np.array([-0.41, -1.0, 0.0])
            )
            axis = unit(axis * 0.47 + align)
            length = rng.uniform(2.61, 4.21) * steps * (length_scale if layer < 2 else 1.0)
            q, t = warp.whisker(
                axis,
                length,
                rng.uniform(0.41, 0.92),
                rng.uniform(-0.44, 0.6) * length,
                rng.uniform(0.13, 0.41) * length,
                steps,
                rng,
            )
            moving = warp.test(q, t, pin, j, frames, d["rotation"], trees)
            if moving is None:
                continue
            f.append(t + len(pins))
            v.extend(moving[0])
            pins.extend([pin] * len(q))
            break
    if len(v) < 148:
        raise ValueError("sparse fraying")
    return np.array(v), np.vstack(f), np.array(pins)
