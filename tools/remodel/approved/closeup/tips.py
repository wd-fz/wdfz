"""Fit five nail plates on the surface of the individual distal phalanges."""

import numpy as np


def fit(v, f, nail, original):
    from mathutils import Vector
    from meshutil import adjacency, vertex_normals
    from pupils.shape import bvh
    from scipy.sparse.csgraph import connected_components

    # The original five nail beds provide a longitudinal and transverse
    # axis. Reconstruct each plate over its own distal phalanx.
    surface = bvh(v, f)
    _, g = connected_components(adjacency(original, len(nail)))
    axis = vertex_normals(nail, original)

    def unit(q):
        return q / np.linalg.norm(q)

    q = []
    fs = []
    uvs = []
    contacts = []
    normals = []
    n, m = 7, 6
    grid = np.arange(n * m).reshape(n, m)
    j = grid[:-1, :-1].ravel()
    tris = np.vstack([np.c_[j, j + 1, j + m], np.c_[j + m, j + 1, j + m + 1]])
    for digit in range(5):
        b = nail[g == digit]
        origin = b.mean(0)
        up = unit(axis[g == digit].mean(0))
        _, _, vh = np.linalg.svd(b - origin, full_matrices=False)
        along = vh[0] * -np.sign(vh[0, 2])
        lateral = unit(np.cross(along, up))
        along = unit(np.cross(up, lateral))
        x, y = np.meshgrid(np.linspace(-1.0, 1.0, m), np.linspace(-1.0, 1.0, n))
        x = x.ravel()
        y = y.ravel()
        length = np.array([5.46, 5.76, 5.76, 5.51, 4.62])[digit]
        width = [3.01, 3.54, 3.43, 3.29, 2.89][digit]
        u = (
            x * (1.0 - 0.2 * y**4 - 0.05 * y) * width
            + [-1.33, 0.35, 0.62, 0.14, -0.21][digit]
            + [0.99, -0.16, -0.23, -0.24, 0.14][digit] * y
        )
        t = y * (1.0 - 0.16 * x**4) * length - [0.56, 0.96, 1.34, 1.01, 0.87][digit]
        pts = origin + u[:, None] * lateral + t[:, None] * along
        shell = []
        for idx, p in enumerate(pts):
            point, normal, k, _ = surface.ray_cast(Vector(p + up * 21.0), Vector(-up), 32.0)
            if point is None:
                raise ValueError(f"nail {digit} point {idx} misses pad")
            norm = unit(np.array(normal) + up * 2.0)
            height = (
                0.371
                + 0.211 * (digit == 0)
                + 0.291 * (1.0 - x[idx] ** 2) * (1.0 - 0.7 * y[idx] ** 2)
            )
            shell.append(np.asarray(point) + height * norm)
            contacts.append(k)
            normals.append(norm)
        fs.append(tris + len(q))
        q.extend(shell)
        uvs.append(np.c_[0.5 + x * 0.46, 0.5 - y * 0.46])
    return np.array(q), np.vstack(fs), np.vstack(uvs), np.array(contacts), np.array(normals)
