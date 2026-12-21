"""Redistribute edits through adjacent vertices without turning triangles inside out."""

import numpy as np
from scipy.sparse import csr_matrix, diags


def unit(a):
    return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-12)


def constrain(v, t, q, A=None, verbose=True, min_area=0.25, min_cos=0.25):
    n = len(v)
    if A is None:
        edges = np.concatenate((t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]))
        A = csr_matrix((np.ones(len(edges)), edges.T), shape=(n, n))
        A = A + A.T
        A.data[:] = 1.0
        A = diags(1.0 / np.maximum(A.sum(1).A1, 1)) @ A

    def area(q):
        a, b, c = q[t].transpose(1, 0, 2)
        return np.cross(b - a, c - a)

    initial = area(v)
    ref = unit(initial)
    sz = np.linalg.norm(initial, axis=1)
    start = q.copy()
    for step in range(250):
        current = area(q)
        area_old = (ref * current).sum(1)
        bound = np.maximum(sz * min_area, min_cos * np.linalg.norm(current, axis=1))
        bad = (sz > 1e-10) & (area_old < bound * 0.999)
        if verbose and step == 0:
            print("sculpted", len(v), "vertices, constraining", bad.sum(), "faces")
        if not bad.any():
            break
        faces = t[bad]
        opposite = q[faces[:, [1, 2, 0]]] - q[faces[:, [2, 0, 1]]]
        grad = np.cross(opposite, ref[bad, None, :])
        delta = ((bound[bad] * 1.02 - area_old[bad]) / np.maximum(1e-15, (grad * grad).sum((1, 2))))[
            :, None, None
        ] * grad
        offset = np.zeros_like(q)
        np.add.at(offset, faces, delta)
        offset /= np.maximum(1, np.bincount(faces.ravel(), minlength=n))[:, None]
        q += offset + 0.25 * (A @ offset)
    else:
        raise ValueError("unable to preserve triangle orientation")
    if verbose:
        print(
            "projected after",
            step,
            "iterations, peak correction",
            np.linalg.norm(q - start, axis=1).max(),
        )
