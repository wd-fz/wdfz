"""Separate contacting folds of an individual mesh island inside Blender."""

import numpy as np
from condition import constrain, unit
from mathutils.bvhtree import BVHTree
from scipy import sparse


def separate(v, t, q, lip, rounds=24, lateral=0.0):
    edges = np.concatenate((t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]))
    n = len(v)
    adj = sparse.csr_matrix((np.ones(len(edges)), edges.T), shape=(n, n))
    adj = adj + adj.T
    adj.data[:] = 1.0
    avg = sparse.diags(1.0 / np.maximum(1, adj.sum(1).A1)) @ adj

    def patch(pairs):
        mask = np.zeros(n)
        mask[t[pairs.ravel()]] = 1.0
        for _ in range(5):
            mask = np.maximum(mask, 0.45 * mask + 0.55 * avg @ mask)
        return mask[:, None]

    # Lips close towards one another. Estimate upper and lower mucosa
    # from the inward directions on the original, still unaltered topology.
    tri = v[t]
    normal = unit(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]))
    inward = np.zeros_like(q)
    np.add.at(inward, t, -normal[:, None])
    inward = unit(inward)
    for _ in range(2):
        inward = 0.46 * inward + 0.54 * avg @ inward
    start = q.copy()
    for i in range(rounds):
        # Use the actual float32 GLB coordinates even on the final check.
        points = (q / 1000.0).astype(np.float32).astype(float) * 1000
        tree = BVHTree.FromPolygons(points.tolist(), t.tolist(), all_triangles=True)
        hits = np.array(
            sorted((a, b) for a, b in tree.overlap(tree) if a < b and not set(t[a]).intersection(t[b]))
        )
        if i == 0:
            initial = len(hits)
        if not len(hits):
            print(
                "self contact",
                initial,
                "->",
                len(hits),
                "max change (mm)",
                np.linalg.norm(q - start, axis=1).max(),
            )
            return
        w = patch(hits)
        if i == 0:
            smooth = q.copy()
            for _ in range(6):
                smooth += 0.34 * w * (avg @ smooth - smooth)
            for _ in range(4):
                smooth += 0.375 * (avg @ smooth - smooth)
            side = inward[:, 1] + 0.18 * (smooth[:, 1] - q[:, 1])
            direction = np.zeros_like(q)
            direction[:, 1] = np.tanh(side * 1.8)
            # R03 rolls both corners inwards, away from the centre seam.
            if lateral:
                direction[:, 0] = lateral * np.tanh(inward[:, 0] * 2.8)
        q += w * (0.296 * (avg @ q - q) + lip * direction)
        constrain(v, t, q, avg, verbose=False)
    raise ValueError(f"{len(hits)} remaining intersections, check local shape")
