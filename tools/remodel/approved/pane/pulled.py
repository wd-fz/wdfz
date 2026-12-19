"""Catch loose warp at the upper arm and test it against the moving tracksuit."""

import numpy as np
from pupils.shape import bvh, unit
from wraith import warp


def pins(a, items, sel, rims):
    from clearance import Rig

    offset = len(items[0][0]) + len(items[1][0])
    edges = [offset + edge for edge in rims]
    hits = [np.searchsorted(sel, e) for e in edges]
    if any(not np.array_equal(sel[idx], edge) for idx, edge in zip(hits, edges)):
        raise ValueError("lost sleeve seam")
    d = warp.motion(a, hits, edges, (0, 2, 3))
    rig = Rig(a.g)
    drill = next(c for c in a.doc["animations"] if c["name"] == "drill_loop")
    pose = np.array([rig.pose(drill, x) for x in (0.16, 0.21, 0.405, 0.425, 0.45, 0.72, 0.76)])
    moving = np.hstack(
        [np.array([Rig.skin(a.parts[i], m) * 1000 for m in pose]) for i in (0, 2, 3)]
    )
    p = a.parts[0]
    j = p["JOINTS_0"][d["pins"]]
    w = p["WEIGHTS_0"][d["pins"]]
    d["rotation"] = np.concatenate(
        [d["rotation"], np.einsum("ik,tikab->tiab", w, pose[:, j, :3, :3])]
    )
    d["frames"] = np.concatenate([d["frames"], moving])
    return d


def weave(d):
    rng = np.random.default_rng(70612)
    frames = d["frames"]
    stage = [[bvh(p, d["obstacles"])] for p in frames]
    roots = []
    positions = []
    triangles = []
    for edge, n in enumerate([6, 8]):
        lo, hi = d["breaks"][edge : edge + 2]
        for i in range(n):
            for _ in range(72):
                j = rng.integers(lo, hi)
                pin = d["pins"][j]
                if pin in roots:
                    continue
                axis = unit(np.array([-0.89, 0.13, -0.23]) + d["outward"][j] * 0.39)
                length = rng.uniform(6.74, 17.2)
                v, t = warp.whisker(
                    axis,
                    length,
                    rng.uniform(0.42, 0.81),
                    rng.uniform(-0.49, 0.21) * length,
                    rng.uniform(0.25, 0.59) * length,
                    5,
                    rng,
                )
                probe = warp.test(v, t, pin, j, frames, d["rotation"], stage)
                if probe is not None:
                    triangles.append(t + len(roots))
                    positions.append(probe[0])
                    roots.extend([pin] * len(v))
                    break
            else:
                raise ValueError(f"X07 thread {edge}/{i}")
    return np.vstack(positions), np.vstack(triangles), np.array(roots)
