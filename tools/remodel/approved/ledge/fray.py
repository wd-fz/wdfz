"""Warp threads at the plastered elbow, split tail and frayed ribbing."""

import numpy as np
from pupils.shape import unit
from wraith import warp


def anchors(a, items, index, rims):
    start = np.cumsum([0] + [len(p[0]) for p in items])
    edges = [start[k] + rim[j] for k, rim in zip([0, 2], rims) for j in (0, 1)]
    edges.extend(start[k] + 37 * 26 + np.arange(11, 25) for k in (1, 2))
    mapped = [np.searchsorted(index, grid) for grid in edges]
    if any(not np.array_equal(index[i], e) for i, e in zip(mapped, edges)):
        raise ValueError("X06 thread lost seam")
    return warp.motion(a, mapped, edges, (1, 2, 3))


def weave(d):
    from pupils.shape import bvh

    rng = np.random.default_rng(38704)
    frames = d["frames"]
    stage = [[bvh(q, d["obstacles"])] for q in frames]
    v = []
    f = []
    pins = []
    for edge, count in enumerate((9, 4, 6, 2, 4, 4)):
        begin, end = d["breaks"][edge : edge + 2]
        for j in range(count):
            for _ in range(90):
                i = rng.integers(begin, end)
                pin = d["pins"][i]
                if pin in pins:
                    continue
                n = d["outward"][i]
                if edge < 2:
                    out = [-0.59, -0.27, 0.87]
                    length = rng.uniform(20.0, 44.0) if edge == 0 else rng.uniform(9.17, 17.3)
                elif edge < 4:
                    out = [-1.0, -0.2, -0.21]
                    length = rng.uniform(8.0, 25.0)
                else:
                    out = [0.81 if edge == 4 else -0.81, -0.21, -0.3]
                    length = rng.uniform(6.0, 11.21)
                axis = unit(np.array(out) + 0.45 * n)
                steps = 7 if edge == 0 and j < 4 else 5 if edge < 4 else 4
                q, t = warp.whisker(
                    axis,
                    length,
                    rng.uniform(0.41, 0.92),
                    length * rng.uniform(-0.46, 0.31),
                    length * rng.uniform(0.27, 0.63),
                    steps,
                    rng,
                )
                result = warp.test(q, t, pin, i, frames, d["rotation"], stage)
                if result is not None:
                    f.append(t + len(pins))
                    pins.extend([pin] * len(q))
                    v.append(result[0])
                    break
            else:
                raise ValueError(f"X06 loose weft {edge}:{j}")
    return np.vstack(v), np.vstack(f), np.array(pins)
