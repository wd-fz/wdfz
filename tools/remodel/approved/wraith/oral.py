import numpy as np
from faculty.topology import loops
from meshutil import adjacency
from pupils.shape import avg, bell, ease
from scipy.sparse.csgraph import connected_components


def cut(v, t):
    x, y, z = v.T
    remove = (z < -74.0) & ((x / 30.0) ** 2 + ((y + 30.0 + 0.17 * x) / 19.0) ** 2 < 1.0)
    f = t[~remove[t].any(1)]
    n, ids = connected_components(adjacency(f, len(v)))
    sel = ids == np.bincount(ids).argmax()
    f = f[sel[f[:, 0]]]
    return v[sel], (np.cumsum(sel) - 1)[f], sel


def weave(a, b, theta, eta):
    # Connect loops with different sample counts in cyclic order.
    i = 0
    j = 0
    n, m = len(a), len(b)
    out = []
    while i < n or j < m:
        u, v = a[i % n], b[j % m]
        if j == m or (
            i < n
            and theta[(i + 1) % n] + 2 * np.pi * ((i + 1) // n)
            < eta[(j + 1) % m] + 2 * np.pi * ((j + 1) // m)
        ):
            out.append((v, a[(i + 1) % n], u))
            i += 1
        else:
            out.append((v, b[(j + 1) % m], u))
            j += 1
    return np.array(out, dtype=int)


def mouth(v, t):
    v, t, orig = cut(v, t)
    ring = next(e for e in loops(t) if len(e) == 40)
    r = v[ring]
    theta = np.unwrap(np.arctan2((r[:, 1] + 30.0 + 0.17 * r[:, 0]) / 22.0, r[:, 0] / 33.0))
    A = avg(t, len(v))
    phase = theta - np.linspace(-np.pi, np.pi, 40, endpoint=False)
    for _ in range(6):
        phase = 0.5 * phase + 0.25 * (np.roll(phase, 1) + np.roll(phase, -1))
    base = np.linspace(-np.pi, np.pi, 40, endpoint=False)
    theta = base + phase
    offset = np.zeros_like(v)
    delta = np.c_[
        32.8 * np.cos(theta),
        -29.8 - 0.17 * 32.8 * np.cos(theta) + 21.3 * np.sin(theta),
        -107.5 + 13.7 * np.cos(theta) ** 2 + 5.1 * np.minimum(0.0, np.sin(theta)) ** 2,
    ]
    target = 0.45 * r + 0.55 * delta
    for _ in range(9):
        offset = 0.82 * (A @ offset)
        offset[ring] = target - r
    v += offset
    points = [v]
    faces = [t]
    prev = ring
    offset = len(v)
    count = 56
    phi = np.linspace(-np.pi, np.pi, count, endpoint=False)
    phi += theta[0] + np.pi
    x0 = 32.8 * np.cos(phi)
    y0 = -29.8 - 0.17 * x0 + 21.3 * np.sin(phi)
    front = -107.5 + 13.7 * np.cos(phi) ** 2 + 5.1 * np.minimum(0.0, np.sin(phi)) ** 2
    top = np.sin(phi) > 0.0
    profile = np.sign(np.sin(phi)) * np.abs(np.sin(phi)) ** 0.86
    # Broad upper lip with a short raised corner above the exposed canine.
    for j, (span, upper, lower, depth) in enumerate(
        [
            (30.0, 18.2, 18.9, -108.2),
            (28.8, 16.0, 16.7, -109.8),
            (27.7, 13.9, 14.7, -111.7),
            (26.65, 12.6, 13.2, -113.2),
            (26.05, 11.4, 12.1, -114.1),
            (25.7, 10.2, 11.0, -114.38),
            (25.4, 9.0, 9.6, -113.9),
            (25.1, 8.1, 8.55, -113.2),
            (24.85, 7.3, 7.75, -112.25),
            (24.55, 6.5, 7.2, -110.85),
            (24.36, 6.1, 6.96, -109.4),
            (24.25, 6.06, 6.94, -107.6),
            (24.5, 6.4, 7.3, -106.0),
            (25.3, 7.5, 8.5, -103.5),
            (26.5, 10.1, 10.9, -99.3),
            (27.4, 13.1, 12.7, -94.1),
            (27.8, 14.5, 13.9, -89.65),
            (26.7, 14.8, 14.3, -85.0),
            (24.1, 13.47, 12.95, -80.4),
            (19.9, 11.5, 10.7, -76.0),
            (14.1, 8.1, 7.6, -73.2),
            (7.7, 4.16, 4.0, -71.65),
        ]
    ):
        c = np.cos(phi)
        fade = ease((j + 1.0) / 5.0) * ease((20.0 - j) / 6.0)
        x = span * c - 1.59 * fade
        asym = 1.0 - 0.27 * ease((x + 3.0) / 20.0) * fade
        y = -32.6 - 0.132 * x + np.where(top, upper, lower) * profile * asym
        y += fade * (2.62 * bell(x, -17.5, 11.0) + 1.16 * c**2)
        y += (
            fade
            * np.where(top, 1.05 * bell(abs(x), 5.0, 4.0), -0.39 * bell(x, 0.0, 8.0))
            * profile**2
        )
        z = depth + (12.4 if j < 14 else 8.0) * c**2
        z += fade * (
            2.61 * bell(x, 17.0, 8.0) + 0.6 * np.where(top, 0.0, 1.0) + 0.4 * np.sin(0.33 * x)
        )
        xyz = np.c_[x, y, z]
        if j < 2:
            xyz += (0.43 if j == 0 else 0.18) * (np.c_[x0, y0, front] - xyz)
        ids = offset + np.arange(count)
        if j == 0:
            faces.append(weave(prev, ids, theta, phi))
        else:
            faces.extend(
                (
                    np.c_[np.roll(prev, -1), prev, ids],
                    np.c_[ids, np.roll(ids, -1), np.roll(prev, -1)],
                )
            )
        points.append(xyz)
        offset += count
        prev = ids
    faces.append(np.c_[np.roll(prev, -1), prev, np.full(count, offset)])
    points.append(np.array([[-0.13, -32.6, -71.08]]))
    return np.vstack(points), np.vstack(faces), orig


def arch():
    # Twelve closed crowns, top and bottom follow two different arcs.
    vertices = []
    faces = []
    phi = np.arange(8) * np.pi * 0.25 + np.pi * 0.125

    def curve(x):
        return np.sign(x) * np.abs(x) ** 0.61

    for side in [1, -1]:
        guides = (
            [-20.5, -14.5, -8.5, -1.8, 5.4, 11.35, 16.75]
            if side > 0
            else [-19.9, -13.92, -8.06, -2.0, 4.05, 10.0, 15.8]
        )
        for i, (l, r) in enumerate(zip(guides, guides[1:])):
            center = (l + r) / 2.0
            tilt = 0.233 * np.sin(i * 2.14 + side * 0.5)
            edge = (
                [0.30, 0.74, 0.16, 0.11, 0.39, 0.65]
                if side > 0
                else [0.14, 0.61, 0.18, 0.47, 0.28, 0.43]
            )[i]
            length = (
                [6.05, 7.41, 8.45, 8.82, 7.6, 6.18]
                if side > 0
                else [6.1, 6.5, 6.67, 7.4, 7.16, 5.92]
            )[i]
            profile = np.array(
                [
                    [0.0, 0.6, 0.46],
                    [0.081, 0.95, 0.74],
                    [0.37, 1.0, 1.0],
                    [0.72, 0.92, 0.97],
                    [0.95, 0.63, 0.55],
                ]
            )
            slope = profile[:, 0, None]
            along = np.r_[-0.041, (slope + np.zeros((5, 8))).ravel(), 1.0]
            dx = np.r_[
                0.0, (0.48 * (r - l) * profile[:, 1, None] * curve(np.cos(phi))).ravel(), 0.0
            ]
            dz = np.r_[0.0, (1.94 * profile[:, 2, None] * curve(np.sin(phi))).ravel(), 0.0]
            x = center + dx + 0.264 * tilt * (along - 0.4)
            crown = (
                0.65 * edge
                + (0.17 if i == 3 else 0.0)
                + length * along
                + tilt * dx * ease((0.6 - along) / 0.4)
            )
            crown += (
                0.48
                * ease((0.31 - along) / 0.27)
                * ease((-0.16 - dz) / 0.9)
                * np.sin(i * 1.7 + dx * 0.83) ** 2
            )
            y = (
                -32.6
                - 0.132 * x
                + 2.62 * bell(x, -17.5, 11.0)
                + 1.16 * (x / 24.0) ** 2
                - 0.7
                + side * crown
            )
            z = (
                -91.48
                + 0.0202 * x * x
                + dz
                + 0.42 * np.cos(i * 4.3)
                + 0.89 * along
                + (1.0 - side) * 0.74
            )
            z += 0.58 * np.cos(3.6 * i + side * 2.0) * (1.0 - along) + 0.108 * dx * side
            x += 0.19 * np.sin(i + side) * along
            q = np.c_[x, y, z]
            idx = np.arange(40).reshape(5, 8) + 1
            nxt = np.roll(idx, -1, 1)

            def block(a, b, c):
                return np.stack(np.broadcast_arrays(a, b, c), axis=-1).reshape(-1, 3)

            f = np.vstack(
                [
                    block(0, idx[0], nxt[0]),
                    block(nxt[:-1], idx[:-1], idx[1:]),
                    block(nxt[:-1], idx[1:], nxt[1:]),
                    block(41, nxt[-1], idx[-1]),
                ]
            )
            if side < 0:
                f = f[:, ::-1]
            faces.append(f + 42 * len(vertices))
            vertices.append(q)
    return np.vstack(vertices), np.vstack(faces)


def sockets(v, t):
    """Fit the hidden root faces to the inner contour without crossing it."""
    from mathutils import Vector
    from pupils.shape import bvh

    q, f = arch()
    from .skull import sagittal

    q = sagittal(q)
    mesh = bvh(v, t)
    for index, p in enumerate(q.reshape(12, 42, 3)):
        side = 1.0 if index < 6 else -1.0
        axis = Vector((0.0, side, 0.0))
        ids = np.r_[25:42]
        gap = np.array([mesh.ray_cast(Vector(x), axis, 30.0)[-1] for x in p[ids]])
        if gap.dtype == object or gap.min() <= 0.05:
            raise ValueError("tooth root")
        weight = np.r_[np.full(8, 0.33), np.full(8, 0.82), 1.0]
        p[ids, 1] += side * weight * (gap - 0.04)
    if mesh.overlap(bvh(q, f)):
        raise ValueError("dental clearance")
    return q, f
