"""Pick actual rim vertices, and test each hanging thread in moving local frames."""

import numpy as np
from meshutil import vertex_normals
from pupils.shape import bvh, normal, self_hits, unit

from .linen import grid


def pins(a, panels, edges):
    coat = a.parts[1]
    v = coat["POSITION"].astype(float) * 1000.0
    ids = []
    for obj, ring in zip(panels, edges):
        ids.append([np.argmin(np.linalg.norm(v - q, axis=1)) for q in obj[0][ring]])
    hem = panels[0][0][: 65 * 69].reshape(65, 69, 3)[62]
    ids.append([np.argmin(np.linalg.norm(v - q, axis=1)) for q in hem])
    return motion(a, ids, edges, (1, 6, 7))


def motion(a, ids, edges, obstacles):
    from clearance import Rig

    coat = a.parts[obstacles[0]]
    rig = Rig(a.g)
    clip = a.doc["animations"][1]
    # The tie follows the skinned rim exactly. For wisps less than a palm
    # long the loose end can use the same transform as the root.
    pose = [np.broadcast_to(np.eye(4), (23, 4, 4))]
    pose.extend(rig.pose(clip, t) for t in np.arange(16) / 16.0)
    pos = []
    tris = []
    for i in obstacles:
        p = a.parts[i]
        tris.append(p["indices"].astype(int) + sum(x.shape[1] for x in pos))
        pos.append(np.array([Rig.skin(p, m) * 1000.0 for m in pose]))
    ids = np.hstack(ids)
    w = coat["WEIGHTS_0"][ids]
    j = coat["JOINTS_0"][ids]
    rot = np.einsum("ik,tikab->tiab", w, np.array(pose)[:, j, :3, :3])
    return dict(
        frames=np.hstack(pos),
        obstacles=np.vstack(tris),
        pins=ids,
        rotation=rot,
        outward=coat["NORMAL"][ids],
        breaks=np.cumsum([0] + [len(e) for e in edges]),
    )


def whisker(axis, length, width, drift, lean, n, rng):
    t = np.linspace(0.0, 1.0, n)
    horizontal = unit(np.cross([0.0, 1.0, 0.0], axis) + np.array([0.12, 0.0, 0.19]))
    start = t * (1.0 - t)
    phase = rng.uniform(0.0, 2.0 * np.pi)
    fall = length * (t * 0.67 + t * t * 0.33)
    curl = t * np.sin(phase + t * 11.4) * min(1.53, length * 0.127)
    side = drift * t + curl + min(1.42, length * 0.09) * start * np.sin(t * 13.1)
    push = 0.225 + t * lean + start * min(12.0, length * 0.98)
    paths = push[:, None] * axis + side[:, None] * horizontal - fall[:, None] * [0.0, 1.0, 0.0]
    forward = unit(np.gradient(paths, axis=0))
    direction = unit(np.cross(forward, axis + 0.23 * horizontal))
    bias = rng.uniform(-0.96, 0.96) + 0.46 * np.cos(t * 9.17 + phase)
    tangent = direction * np.cos(bias[:, None]) + np.cross(direction, forward) * np.sin(
        bias[:, None]
    )
    spread = width * (0.91 + 0.23 * np.cos(t * 12.2 + phase)) * (1.0 - 0.86 * t)
    spread[0] = 0.084
    d = tangent * spread[:, None]
    return np.stack([paths - d, paths + d], axis=1).reshape(-1, 3), grid(n, 1)


def test(v, t, pin, j, frames, rot, stage):
    if np.min((unit(vertex_normals(v, t)[t].mean(1)) * normal(v, t)).sum(1)) < 0.46:
        return None
    if len(self_hits(v, t)):
        return None
    moving = frames[:, pin, None, :] + np.einsum("tij,nj->tni", rot[:, j], v)
    trees = []
    for w, cloth in zip(moving, stage):
        tree = bvh(w, t)
        if any(tree.overlap(sheet) for sheet in cloth):
            return None
        trees.append(tree)
    for q, tree in zip(stage, trees):
        q.append(tree)
    return moving


def strands(d):
    rng = np.random.default_rng(19123)
    frames = d["frames"]
    obstacles = d["obstacles"]
    stage = [[bvh(p, obstacles)] for p in frames]
    pins = d["pins"]
    rot = d["rotation"]
    roots = [
        (1, 54, 44.0, 9, 1.24),
        (0, 30, 42.0, 9, 0.96),
        (1, 36, 35.0, 8, 1.14),
        (1, 9, 30.0, 7, 0.89),
        (0, 2, 28.0, 7, 1.01),
        (1, 1, 21.0, 6, 0.98),
        (1, 40, 23.0, 6, 0.85),
        (0, 13, 19.0, 6, 0.79),
        (1, 62, 24.0, 7, 0.93),
        (1, 28, 22.0, 6, 0.93),
        (1, 49, 19.0, 5, 0.83),
        (0, 19, 15.0, 5, 0.93),
    ]
    for _ in range(72):
        k = int(rng.choice([1, 1, 0, 2, 2, 2]))
        index = rng.integers([36, 66, 69][k])
        n = int(rng.choice([4, 4, 5]))
        length = rng.uniform(5.4, 19.0) * (n / 5.0)
        roots.append((k, index, length, n, rng.uniform(0.44, 0.83)))
    V = []
    T = []
    I = []
    size = 0
    for layer, target, length, count, width in roots:
        if size + 2 * count > 312:
            continue
        for _ in range(24 if count >= 6 else 10):
            j = int((target + rng.integers(-4, 5)) % [36, 66, 69][layer] + d["breaks"][layer])
            pin = pins[j]
            if pin in I:
                continue
            axis = d["outward"][j].astype(float)
            x, y, z = frames[0, pin]
            if layer == 1:
                axis = unit(axis + unit(np.array([x - 206.0, 0.12, z + 8.0])) * 0.74)
            elif layer == 0:
                axis = unit(axis + np.array([-0.32, 0.0, -0.53]))
            else:
                axis = unit(0.63 * axis + np.array([x * 0.001, -1.0, z * 0.001]))
            v, t = whisker(
                axis,
                length,
                width,
                rng.uniform(-0.4, 0.47) * length,
                rng.uniform(0.096, 0.57) * length,
                count,
                rng,
            )
            moving = test(v, t, pin, j, frames, rot, stage)
            if moving is not None:
                V.extend(moving[0])
                I.extend([pin] * len(v))
                T.append(t + size)
                size += len(v)
                break
    if size < 298:
        raise ValueError("sparse fraying")
    return np.stack(V), np.vstack(T), np.array(I)


def attach(a, v, t, pins, strand_index=0, cloth_index=1):
    from . import chart

    p = a.parts[strand_index]
    chart.install(p, v, t)
    for key in ["JOINTS_0", "WEIGHTS_0"]:
        p[key] = a.parts[cloth_index][key][pins]
