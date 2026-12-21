"""Open collar, knot, shirt front and lapel of the close-up jacket."""

import numpy as np
from meshutil import vertex_normals
from pupils.shape import bell, ease


def coat():
    # An uninterrupted surface surrounds the neck. Fold the outer plies
    # progressively further forward to keep both flaps legible at a slant.
    profile = np.array(
        [
            # drop, width, depth front/back, front scoop, raised shoulders
            [132.0, 48.0, 50.0, 47.0, 22.0, 0.0],
            [111.0, 48.0, 50.0, 48.0, 23.0, 0.0],
            [92.0, 48.5, 50.0, 48.0, 23.0, 0.0],
            [88.0, 50.0, 51.0, 50.0, 24.0, 0.0],
            [88.4, 53.0, 54.0, 53.0, 24.0, 0.0],
            [93.0, 55.0, 58.0, 55.0, 23.0, 0.0],
            [108.0, 57.0, 63.0, 57.0, 21.0, 3.0],
            [118.0, 61.0, 69.0, 60.0, 21.0, 7.0],
            [122.0, 74.0, 71.0, 65.0, 21.0, 10.0],
            [124.0, 82.0, 73.0, 68.0, 21.0, 12.0],
            [130.0, 92.0, 77.0, 73.0, 20.0, 15.0],
            [139.0, 111.0, 84.0, 79.0, 16.0, 16.0],
            [148.0, 133.0, 91.0, 84.0, 13.0, 18.0],
            [157.0, 156.0, 97.0, 86.0, 11.0, 20.0],
            [166.0, 175.0, 103.0, 88.0, 10.0, 21.0],
            [178.0, 190.0, 106.0, 89.0, 9.0, 22.0],
            [194.0, 201.0, 108.0, 89.0, 8.0, 23.0],
            [211.0, 209.0, 109.0, 91.0, 7.0, 23.0],
            [230.0, 214.0, 111.0, 92.0, 6.0, 24.0],
            [251.0, 216.0, 112.0, 93.0, 4.0, 24.0],
            [281.0, 219.0, 113.0, 94.0, 3.0, 23.0],
            [311.0, 222.0, 114.0, 95.0, 1.0, 22.0],
            [343.0, 223.0, 116.0, 96.0, 0.0, 0.0],
        ]
    )
    height, W, F, B, U, D = profile.T[:, :, None]
    n = 90
    j = np.arange(n) / n
    phi = np.pi * (j * 2.0 - 1.0)
    theta = phi - 0.464 * np.sin(phi)
    c, s = np.cos(theta), np.sin(theta)
    z = 13.0 - np.where(c > 0.0, F, B + 8.0 * ease((86.0 - B) / 16.0)) * c
    x = W * s
    side = np.sign(x)
    a = abs(x)
    y = -height - U * c + D * np.abs(s) ** 2.1
    y += side * bell(a, 101.0, 75.0) * ease((-y - 89.0) / 58.0) * 3.3
    # The outer front of the collar slopes down into two points.
    row = np.broadcast_to(np.arange(len(profile))[:, None], x.shape)
    front = ease((c - 0.03) / 0.49)[None, :]
    flap = bell(row, 6.8, 1.81) * bell(abs(theta), 0.59, 0.37)
    y -= front * (18.0 * flap + 1.18 * side * flap)
    lapel = a - 67.0 - 0.207 * (y + 146.0) + 0.012 * np.maximum(y + 163.0, 0.0) ** 2
    fold = ease((row - 7.0) / 5.0) * front
    drop = front * (5.21 * flap + 3.0 * bell(row, 4.0, 1.3))
    coat = fold * (
        3.0 * np.cos(x * 0.158 + y * 0.017) + 7.0 * bell(lapel, 0.0, 7.3) + 6.0 * bell(x, 0.0, 17.0)
    )
    z = z - drop - coat
    y -= ease((row - 1.0) / 3.0) * (np.cos(theta * 3.4 + 1.0) + np.sin(theta * 4.6 - 0.12 * row))
    v = np.stack([x, y, z], -1)
    m = len(profile)
    ids = np.arange(m * n).reshape(m, n)
    loops = np.c_[ids, ids[:, 0]]
    seams = np.arange(m * (n + 1)).reshape(m, n + 1)

    def tris(i):
        a, b = i[:-1, :-1].ravel(), i[1:, :-1].ravel()
        return np.vstack([np.c_[a, a + 1, b], np.c_[b, a + 1, b + 1]])

    t = tris(seams)
    normal = vertex_normals(v.reshape(-1, 3), loops.ravel()[t])
    u = np.linspace(0.005, 0.995, n + 1)
    uv = np.stack(np.meshgrid(u, np.linspace(0.01, 0.99, m)), axis=-1).reshape(-1, 2)
    # Include the fold coordinates in the bake so that piping follows the geometry.
    q = loops.ravel()
    return (
        v.reshape(-1, 3)[q],
        t,
        uv,
        normal[q],
        np.c_[v.reshape(-1, 3)[q], row.ravel()[q], lapel.ravel()[q], flap.ravel()[q]],
    )


def collar():
    v, f, u, n, data = coat()
    u[:, 0] = 0.086 + 0.828 * u[:, 0]
    pieces = [(v, f, u, n, data)]
    h, w = 8, 5
    grid = np.arange(h * w).reshape(h, w)
    b = grid[:-1, :-1].ravel()
    faces = np.vstack([np.c_[b, b + 1, b + w], np.c_[b + w, b + 1, b + w + 1]])
    s, r = np.meshgrid(np.linspace(0.0, 1.0, w), np.linspace(0.0, 1.0, h))
    # Upper edge, then the unbuttoned points in front of the tie.
    for sign in (-1.0, 1.0):
        inner = np.array(
            [
                [14.0, -117.0, -51.0],
                [16.0, -124.0, -55.0],
                [19.0, -131.0, -58.0],
                [23.0, -139.0, -64.0],
                [28.0, -148.0, -75.0],
                [33.0, -156.0, -84.0],
                [37.0, -163.0, -91.0],
                [40.0, -170.0, -98.0],
            ]
        )
        outer = np.array(
            [
                [44.0, -101.0, -25.0],
                [46.0, -107.0, -28.0],
                [48.0, -114.0, -33.0],
                [50.0, -121.0, -39.0],
                [51.0, -129.0, -46.0],
                [51.0, -138.0, -56.0],
                [48.0, -150.0, -73.0],
                [43.0, -166.0, -95.0],
            ]
        )
        q = inner[:, None, :] + (outer - inner)[:, None, :] * s[:, :, None]
        q[:, :, 0] *= sign
        q[:, :, 1] += sign * 1.67 * r
        q[:, :, 2] -= 4.81 * np.sin(np.pi * s)
        q = q.reshape(-1, 3)
        uv = np.c_[0.008 + 0.071 * s.ravel(), 0.051 + 0.89 * r.ravel()]
        if sign > 0:
            uv[:, 0] = 1.0 - uv[:, 0]
        t = faces[:, :: int(sign)]
        a = np.c_[q, 1.0 + s.ravel(), np.full(len(q), -220.0), r.ravel()]
        pieces.append((q, t + sum(len(j[0]) for j in pieces), uv, vertex_normals(q, t), a))
    return tuple(np.vstack(g) for g in zip(*pieces))
