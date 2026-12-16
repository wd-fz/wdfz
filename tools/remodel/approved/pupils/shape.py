"""Fold correction and local face-quality constraints in Blender millimetres."""

import numpy as np
from meshutil import adjacency, vertex_normals
from scipy.sparse import diags


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def ease(v):
    t = np.clip(v, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def bell(x, center, radius):
    return np.exp(-(((x - center) / radius) ** 2))


def delivered(q):
    return (q * 0.001).astype(np.float32).astype(float) * 1000.0


def bvh(q, t):
    from mathutils.bvhtree import BVHTree

    return BVHTree.FromPolygons(delivered(q).tolist(), t.tolist(), all_triangles=True)


def self_hits(v, t):
    tree = bvh(v, t)
    return np.asarray(
        sorted((i, j) for i, j in tree.overlap(tree) if i < j and not set(t[i]).intersection(t[j])),
        int,
    ).reshape(-1, 2)


def normal(v, t):
    q = v[t]
    n = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])
    return unit(n)


def avg(t, n):
    A = adjacency(t, n)
    return diags(1.0 / np.maximum(1.0, A.sum(1).A1)) @ A


def gentle(t, q, weight, passes, strength=0.54, restore=0.17):
    A = avg(t, len(q))
    w = weight[:, None]
    for i in range(passes):
        q += strength * w * (A @ q - q)
        if restore:
            q -= restore * w * (A @ q - q)


def improve(v, t, q, ratio=0.25):
    A = avg(t, len(v))

    def area(q):
        a, b, c = q[t].transpose(1, 0, 2)
        return np.cross(b - a, c - a)

    initial = area(v)
    wanted = np.maximum(0.038, np.linalg.norm(initial, axis=1) * ratio)
    for i in range(160):
        n = vertex_normals(q, t)
        u = unit(n[t].mean(1))
        actual = area(q)
        size = np.sum(actual * u, axis=1)
        bound = np.maximum(wanted, 0.275 * np.linalg.norm(actual, axis=1))
        bad = size < bound
        if not bad.any():
            return q
        f = t[bad]
        opposite = q[f[:, [1, 2, 0]]] - q[f[:, [2, 0, 1]]]
        grad = np.cross(opposite, u[bad, None, :])
        step = (bound[bad] * 1.09 - size[bad]) / np.maximum(1e-12, (grad * grad).sum((1, 2)))
        delta = np.zeros_like(q)
        np.add.at(delta, f, grad * step[:, None, None])
        delta /= np.maximum(1, np.bincount(f.ravel(), minlength=len(q)))[:, None]
        q += delta + 0.11 * (A @ delta)
    raise ValueError(f"unresolved triangle constraint on {bad.sum()} faces")


def repair(v, t, q, ratio=0.25):
    """Open the folds along their own edges, then redistribute compressed areas.

    Rechecking after area projection matters near the mouth and behind the ear.
    Some of the original polygons already face into the neighbouring surface.
    """
    A = avg(t, len(v))
    for _ in range(5):
        for _ in range(85):
            hits = self_hits(q, t)
            align = (unit(vertex_normals(q, t)[t].mean(1)) * normal(q, t)).sum(1)
            bad = align < 0.2
            if not len(hits) and not bad.any():
                break
            w = np.zeros(len(q))
            w[t[hits.ravel()]] = 1.0
            w[t[bad]] = 1.0
            for _ in range(4):
                w = np.maximum(w, 0.34 * w + 0.66 * (A @ w))
            q += 0.52 * w[:, None] * (A @ q - q)
        q = improve(v, t, q, ratio)
        if not len(self_hits(q, t)):
            return delivered(q)
    raise ValueError("unresolved island self-intersection")
