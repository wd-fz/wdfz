"""Keep the broken threads anchored to the two cuts and both cuffs."""

import numpy as np
from pupils.shape import unit
from wraith import warp


def prepare(a, b, panels, sel, rims):
    from clearance import Rig

    start = np.cumsum([0] + [len(i[0]) for i in panels])
    edges = [rim[1] + start[k] for k, rim in enumerate(rims)]
    edges.extend(start[k] + 37 * 26 + np.r_[0:8, 25:36] for k in (1, 2))
    ids = [np.searchsorted(sel, e) for e in edges]
    if any(not np.array_equal(sel[idx], edge) for idx, edge in zip(ids, edges)):
        raise ValueError("lost the edge of a tear")
    d = warp.motion(a, ids, edges, (1, 2, 3))
    # The standing pupil can also exercise, including an overhead reach.
    rig = Rig(a.g)
    drill = next(c for c in a.doc["animations"] if c["name"] == "drill_loop")
    pose = np.array([rig.pose(drill, x) for x in (0.16, 0.21, 0.405, 0.425, 0.45, 0.72, 0.76)])
    moving = np.hstack([np.array([Rig.skin(p, m) * 1000.0 for m in pose]) for p in a.parts[1:4]])
    p = a.parts[1]
    j = p["JOINTS_0"][d["pins"]]
    w = p["WEIGHTS_0"][d["pins"]]
    d["rotation"] = np.concatenate(
        [d["rotation"], np.einsum("ik,tikab->tiab", w, pose[:, j, :3, :3])]
    )
    d["frames"] = np.concatenate([d["frames"], moving])
    d["rest"] = np.vstack([p["POSITION"].astype(float) * 1000.0 for p in b.parts[1:4]])
    d["drape"] = b.parts[1]["NORMAL"][d["pins"]]
    return d


def tufts(d, seated):
    from pupils.shape import bvh

    rng = np.random.default_rng(82054)
    frames = d["rest"][None] if seated else d["frames"]
    normals = d["drape"] if seated else d["outward"]
    turns = np.tile(np.eye(3), (1, len(normals), 1, 1)) if seated else d["rotation"]
    stage = [[bvh(q, d["obstacles"])] for q in frames]
    vs = []
    fs = []
    roots = []
    for edge, n in enumerate([6, 4, 3, 3]):
        lo, hi = d["breaks"][edge : edge + 2]
        for k in range(n):
            count = 5 if edge < 2 or k == 0 else 4
            for _ in range(80):
                index = rng.integers(lo, hi)
                pin = d["pins"][index]
                if pin in roots:
                    continue
                upright = normals[index]
                if edge == 0:
                    outward = [-0.37, 0.0, -0.89]
                elif edge == 1:
                    outward = [0.81, -0.28, -0.65] if seated else [0.19, 0.0, -1.0]
                else:
                    sign = 1.0 if edge == 2 else -1.0
                    outward = [-0.27 * sign, 0.61, -0.78] if seated else [0.62 * sign, -0.59, -0.38]
                axis = unit(np.array(outward) + upright * 0.43)
                length = rng.uniform(6.72, 13.4) if edge < 2 else rng.uniform(4.1, 9.9)
                v, t = warp.whisker(
                    axis,
                    length,
                    rng.uniform(0.38, 0.84),
                    rng.uniform(-0.45, 0.43) * length,
                    rng.uniform(0.24, 0.69) * length,
                    count,
                    rng,
                )
                moving = warp.test(v, t, pin, index, frames, turns, stage)
                if moving is None:
                    continue
                fs.append(t + len(roots))
                vs.append(moving[0])
                roots.extend([pin] * len(v))
                break
            else:
                raise ValueError(f"cannot place thread {edge} {k}")
    return np.vstack(vs), np.vstack(fs), np.array(roots)
