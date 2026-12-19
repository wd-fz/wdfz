"""Blender. Find folds/contacts after vertex reduction and validate the joined seat."""

import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from meshutil import weld

from pupils.shape import bvh, delivered, self_hits

# Skin, eyes, hands and garments have to stay separate. Hair roots, seams,
# interlocking zipper loops and braided bundles are intentional joins.
CLEAR = [
    ("head", "eye"),
    ("head", "bite"),
    ("head", "lapel"),
    ("head", "coat"),
    ("lapel", "hands"),
    ("hands", "coat"),
    ("hands", "trousers"),
    ("coat", "trousers"),
    ("trousers", "shoe"),
    ("trousers", "sock"),
    ("coat", "frayedsleeve"),
    ("lapel", "jersey"),
    ("plait", "coat"),
    ("lapel", "plait"),
    ("plait", "head"),
    ("tail", "coat"),
    ("cord", "plait"),
    ("coil", "coat"),
    ("tape", "coil"),
    ("coil", "lapel"),
    ("tape", "coat"),
    ("flyaways", "head"),
    ("flyaways", "eye"),
    ("flyaways", "lapel"),
    ("flyaways", "coat"),
    ("fringe", "eye"),
    ("fringe", "lapel"),
]


def join(parts):
    v, t = zip(*parts)
    offset = np.cumsum([0] + [len(q) for q in v[:-1]])
    return np.vstack(v), np.vstack([f + k for f, k in zip(t, offset)])


def check(path):
    with np.load(path) as data:
        items = {k: (delivered(data[k + "_v"]), data[k + "_t"]) for k in data["keys"]}
        furniture = [bvh(data[k + "_v"], data[k + "_t"]) for k in data["props"]]
        tubes = dict(zip(data["tubes"], data["counts"]))
        complete = bool(data["complete"])
    bad = {}
    for k, (v, t) in items.items():
        # Test each strand against itself, including the return on the zip pull.
        count = tubes.get(k, 1)
        if count > 1 and not complete:
            continue
        for i, (q, f) in enumerate(zip(np.split(v, count), np.split(t, count))):
            q, f, _ = weld(q, f - i * len(q), 0.0001 if count > 1 else 0.001)
            hits = self_hits(q, f)
            if len(hits):
                bad.setdefault(k, []).extend(hits.ravel() + i * len(f))
    trees = {k: bvh(*value) for k, value in items.items()}
    pairs = CLEAR
    if complete and "polo" in items:
        pairs = CLEAR + [
            ("lapel", "polo"),
            ("lapel", "coat"),
            ("cord", "coat"),
            ("cord", "polo"),
            ("cord", "head"),
        ]
        v, t = join([items[k] for k in ("head", "polo", "coat")])
        v, t, _ = weld(v, t, 0.001)
        if len(self_hits(v, t)):
            raise ValueError("Inner collar intersects neck or jacket")
    for a, b in pairs:
        if a in trees and b in trees:
            for i, j in trees[a].overlap(trees[b]):
                bad.setdefault(a, []).append(i)
                bad.setdefault(b, []).append(j)
    if complete:
        v, t = join([items[k] for k in ("coat", "hands", "lining1", "lining-1")])
        v, t, _ = weld(v, t, 0.001)
        if len(self_hits(v, t)):
            raise ValueError("Cuff or wrist penetrates the sleeve lining")
        edges = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])
        outside, count = np.unique(np.sort(edges), axis=0, return_counts=True)
        ring = v[outside[count == 1]].mean(1)
        if np.any((ring[:, 1] > 750) & (ring[:, 2] < -240) & (abs(ring[:, 0]) > 100)):
            raise ValueError("Open sleeve lining")
        v, t = join(list(items.values()))
        mesh = bpy.data.meshes.new("Classroom")
        mesh.from_pydata(v.tolist(), [], t.tolist())
        mesh.update()
        if mesh.validate(verbose=True, clean_customdata=False):
            raise ValueError("Invalid classroom triangle mesh")
        bpy.data.meshes.remove(mesh)
        # Check the whole mesh below, including lining and accessories.
        items = {"merged": (v, t)}
    for k, (v, t) in items.items():
        if k not in ("merged", "trousers", "coat", "hands", "shoe"):
            continue
        for step in range(6):
            breadth = 0.96 + step * 0.016
            student = bvh(v * [breadth, 1.0, breadth], t)
            for prop in furniture:
                for i, _ in student.overlap(prop):
                    bad.setdefault(k, []).append(i)
    np.savez(path.with_suffix(".errors.npz"), **{k: np.unique(f) for k, f in bad.items()})


if __name__ == "__main__":
    check(Path(sys.argv[-1]))
