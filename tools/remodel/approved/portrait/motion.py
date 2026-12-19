"""Pose triangle surfaces from the approved actors' existing animation clips."""

import numpy as np
from scipy.sparse.csgraph import connected_components

from clearance import Rig
from girl.braid_check import Surface, fcl
from meshutil import adjacency, weld


def component(actor, name, count=None, region=None):
    part = actor.by_name(name)
    v = part["POSITION"].astype(float) * 1000
    mask = np.ones(len(v), bool)
    if count is not None:
        points, faces, at = weld(v, part["indices"], tol=0.001)
        _, g = connected_components(adjacency(faces, len(points)))
        mask = np.isin(np.bincount(g)[g[at]], np.atleast_1d(count))
    if region is not None:
        mask &= region(v)
    if not mask.any():
        raise ValueError(f"No vertices in {name} {count}")
    return Surface(part, lambda _: mask)


def sweep(actor, layers, pairs, frames, extra=None):
    rig = Rig(actor.g)
    minimum = np.full(len(pairs), np.inf)
    poses = 0
    for clip in actor.doc["animations"]:
        for k in np.linspace(0.0, 1.0, frames):
            pose = rig.pose(clip, k)
            objects = {name: layer.posed(pose) for name, layer in layers.items()}
            d = np.array([1000 * fcl.distance(objects[x], objects[y]) for x, y in pairs])
            if not np.isfinite(d).all() or d.min() <= 0.0:
                raise ValueError(f"{actor.role} {clip['name']} {k:.5f} contact at {pairs[d.argmin()]}")
            minimum = np.minimum(minimum, d)
            if extra is not None:
                extra(pose)
            poses += 1
    if not poses:
        raise ValueError("missing actor animation")
    for (a, b), d in zip(pairs, minimum, strict=True):
        print(f"{actor.role}: {poses} poses, {a}/{b} min {d:.3f} mm")
