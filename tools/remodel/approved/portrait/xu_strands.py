"""R04. Preserve all 96 tapering locks. Distribute the roots, relax overlaps and transport each section."""

import numpy as np
from finish_mesh import bell, ease, unit
from meshutil import vertex_normals
from portrait.condition import constrain
from portrait.hair import closest
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import map_coordinates
from scipy.spatial import cKDTree


def ribbons(v, paths, scale):
    # Parallel transport the elliptical cross section of each existing lock.
    u = np.asarray(paths)
    width = np.asarray(scale)[:, None, None, None]
    points = v.reshape(len(u), u.shape[1], 4, 3)
    center = points.mean(2)
    start = unit(np.gradient(center, axis=1))
    goal = unit(np.gradient(u, axis=1))
    axis = np.cross(start, goal)[:, :, None, :]
    dot = (start * goal).sum(-1)[:, :, None, None]
    offset = points - center[:, :, None]
    tmp = np.cross(axis, offset)
    shape = offset + tmp + np.cross(axis, tmp) / (1.0 + dot).clip(0.13)
    return (u[:, :, None, :] + shape * width).reshape(-1, 3)


def align(v, paths, widths):
    from scipy.optimize import linear_sum_assignment

    p = v.reshape(42, 15, 4, 3)
    q = np.array(paths)
    T = unit(np.diff(p.mean(2), axis=1))
    U = unit(np.diff(q, axis=1))
    dot = np.einsum("ikc,jkc->ijk", T, U)
    energy = (np.maximum(0.0, 0.33 - dot) ** 3 * 51.0 + 1.0 - dot).sum(2)
    i, j = linear_sum_assignment(energy)
    r = np.asarray(widths)
    r0 = np.linalg.norm(p - p.mean(2, keepdims=True), axis=3).max((1, 2))
    r = r[j] * r0[j] / r0
    return ribbons(v, q[j], r)


def flow(actor, cap):
    p = actor.by_name("R04_Locks")
    v = p["POSITION"][:6384].astype(float) * 1000.0
    idx = p["indices"]
    t = idx[idx.max(axis=1) < 6384]
    q = v.copy()
    rng = np.random.default_rng(74603)

    def uv(row, c):
        return np.stack(
            [map_coordinates(cap[:, :, j], (row, c), mode="nearest", order=3) for j in range(3)], -1
        )

    for side, base in [(1, 0), (-1, 3192)]:
        trails = []
        width = []
        for i in range(42):
            u = np.linspace(0.0, 1.0, 15)
            tip = rng.uniform(0.01, 0.994)
            top = rng.uniform(77, 124)
            rows = top + u * (159.4 - top)
            dirs = tip + rng.uniform(-0.023, 0.023) * np.sin(np.pi * u)
            end = rng.uniform(2.0, 8.0)
            w = rng.uniform(0.14, 0.40)
            rng.uniform(0.13, 0.87)
            # Flyaways emerge from alternating depths under the part. Their
            # centre lines share the crown tangent, then drift into the sweep.
            if i % 6 == 0:
                m = i // 6
                root = 5.47 + m * 1.59 + 0.21 * np.sin(2.601 * i + side)
                tail = root + 18.6 + 2.7 * np.cos(2.617 * m - 0.48 * side)
                A = 4.25 + 1.31 * np.sin(i * 0.89 + side * 1.37)
                col = A + (7.3 + 4.88 * np.cos(0.71 * m - 2.16 * side)) * u**1.3
                col += 1.21 * np.sin(np.pi * u) * np.cos(3.95 * u + 2.67 * i)
                R = root + (tail - root) * u
                C = col if side > 0 else 108.0 - col
                path = uv(R, C)
                radial = unit(path - [0.0, 1568.0, -2.0])
                lift = -1.32 + ease(u / 0.232) * (2.9 + 1.26 * np.sin(i * 1.47 - 0.97 * side))
                lift += (
                    bell(u, 0.29, 0.24) * (0.9 + 2.55 * np.cos(0.17 * i + side) ** 2) * ease(u / 0.21)
                )
                lift -= ease((u - 0.75) / 0.25) ** 1.2 * 2.9
                path += radial * lift[:, None]
                width.append((0.116 + 0.133 * np.cos(0.713 * i + 0.953 * side) ** 2) / w)
                trails.append(path)
                continue
            R = 15.0 + (rows - 61.0) * (52.0 / 99.0)
            C = 54.0 - side * (1.52 + ((i * 11) % 42) * 1.12 + (dirs - tip) * 38.0)
            bend = 0.57 * np.sin(0.91 * i + 0.18) * np.sin(np.pi * u)
            C += side * bend
            C = 54.0 - side * np.clip((54.0 - C) * side, 1.0, 49.1)
            path = uv(R, C)
            radial = unit(path - [0.0, 1565.0, -3.0])
            lift = -1.4 + ease(u / 0.31) * (2.39 + 1.21 * np.sin(0.38 * i + 0.26))
            lift += bell(u, 0.61, 0.32) * ((i % 7 == 0) * 3.46 + 0.9 * np.sin(5.38 * i))
            lift -= 1.57 * ease((u - 0.73) / 0.27)
            path += radial * lift[:, None]
            path[:, 1] -= (end + 4.26) * u**5
            path[:, 0] += side * (2.37 * np.sin(i * 2.99) - 3.11) * u**6
            trails.append(path)
            width.append((0.25 + 0.28 * np.cos(i * 1.13) ** 2) / w)
        q[base : base + 2520] = align(v[base : base + 2520], trails, width)
        trails = []
        width = []
        for j in range(6):
            rng.uniform(117.0, 129.0)
            rng.uniform(-2.5, 3.0)
            rng.uniform(-1.1, 0.7)
            w = rng.uniform(0.12, 0.29)
            rng.uniform(0.13, 0.87)
            u = np.linspace(0.0, 1.0, 28)
            controls = (
                [
                    [0.0, 39.0, 1606.0, -111.0],
                    [0.21, 46.0, 1591.0, -109.0],
                    [0.48, 56.0, 1572.0, -98.0],
                    [0.79, 67.0, 1555.0, -70.0],
                    [1.0, 68.0, 1533.0, -40.0],
                ]
                if side > 0
                else [
                    [0.0, -62.0, 1607.0, -93.0],
                    [0.25, -63.0, 1589.0, -90.0],
                    [0.53, -67.0, 1564.0, -62.0],
                    [0.78, -71.0, 1540.0, -48.0],
                    [1.0, -67.0, 1514.0, -31.0],
                ]
            )
            a = np.array(controls)
            path = PchipInterpolator(a[:, 0], a[:, 1:])(u)
            sideway = np.array([-1.0, -0.7, 1.5, 6.9, -2.6, 3.3])[j]
            path[:, 1] += (j - 2.5) * 0.99 * (1.0 - ease(u / 0.42))
            path[:, 0] += side * (
                sideway * ease(u / 0.47)
                + 2.01 * np.sin((j + 2.0) * 0.97 + 5.0 * u) * np.sin(np.pi * u)
            )
            path[:, 1] += np.array([1.0, 10.0, -9.0, -3.0, 4.0, 8.0])[j] * ease(u)
            path[:, 2] += np.array([4.0, -5.0, 1.0, 6.0, 1.0, 7.0])[j] * ease(u / 0.54)
            path[:, 2] += np.array([-2.0, 1.0, 6.0, -2.0, -4.0, 2.0])[j] * np.sin(np.pi * u)
            trails.append(path)
            width.append([0.32, 0.23, 0.42, 0.28, 0.29, 0.32][j] / w)
        q[base + 2520 : base + 3192] = ribbons(v[base + 2520 : base + 3192], trails, width)
    from .xu_mesh import pieces

    h, f = next((u, s) for n, part, r, b, u, s, w in pieces(actor) if n == "bob")
    separate(v, q, h, f)
    constrain(v, t, q, min_cos=0.012, min_area=0.015)
    p["POSITION"][: len(v)] = q * 0.001
    n = unit(0.51 * vertex_normals(q, t) + 0.79 * unit(q - [0.0, 1565.0, -4.0]))
    p["NORMAL"][: len(v)] = n
    if "TANGENT" in p:
        tan = p["TANGENT"][: len(v), :3]
        tan[:] = unit(tan - n * (tan * n).sum(-1, keepdims=True))


def orient(v, sizes, q):
    grp = np.repeat(np.arange(len(sizes)), sizes)
    ids = np.r_[0, np.cumsum(sizes)[:-1]]
    seg = np.where(np.diff(grp) == 0)[0]
    dirs = unit(v[seg + 1] - v[seg])
    for i in range(8):
        u = q[seg + 1] - q[seg]
        a = (dirs * u).sum(-1)
        l = np.linalg.norm(u, axis=1)
        first = seg == ids[grp[seg]]
        wrong = a < 0.31 * l
        d = np.zeros_like(q)
        dx = dirs * (0.32 * l - a)[:, None] * wrong[:, None]
        d[seg + 1] += np.where(first[:, None], 1.0, 0.61) * dx
        d[seg] -= np.where(first[:, None], 0.0, 0.39) * dx
        q += d


def separate(v, q, H, ht):
    count = np.array(([15] * 42 + [28] * 6) * 2)
    grp = np.repeat(np.arange(len(count)), count)
    ids = np.r_[0, count.cumsum()[:-1]]
    seg = np.flatnonzero(np.diff(grp) == 0)
    p = q.reshape(-1, 4, 3)
    old = v.reshape(-1, 4, 3)
    rad = np.linalg.norm(p - p.mean(1, keepdims=True), axis=2).max(1)
    u = p.mean(1)
    base = old.mean(1)
    center = u.copy()
    from scipy.ndimage import gaussian_filter1d

    g = ids[count == 15, None] + np.arange(15)
    mask = center[g].mean(1)[:, 1] > 1558.0
    pth = g[mask]
    smooth = gaussian_filter1d(center[pth], 0.83, axis=1, mode="nearest")
    center[pth[:, 1:-1]] = smooth[:, 1:-1]
    for k in range(4):
        roots = center[ids]
        foot, n = closest(H, ht, roots)
        x = ((roots - foot) * n).sum(1)
        correction = np.clip(-(x + 0.84 + rad[ids]), -1.77, 0.0)
        center[ids] += correction[:, None] * n
    for it in range(14):
        orient(base, count, center)
        us = center[seg]
        delta = center[seg + 1] - us
        middle = us + 0.5 * delta
        extent = np.linalg.norm(delta, axis=1) * 0.5
        j, k = cKDTree(middle).query_pairs(2.02 * max(extent) + 2.0, output_type="ndarray").T
        ok = (grp[seg[j]] != grp[seg[k]]) & (
            np.linalg.norm(middle[j] - middle[k], axis=1) < extent[j] + extent[k] + 2.0
        )
        j, k = j[ok], k[ok]
        l, r = seg[j], seg[k]
        a, b, h = delta[j], delta[k], us[j] - us[k]
        aa, ab, bb, ah, bh = [
            np.einsum("ij,ij->i", x, y) for x, y in [(a, a), (a, b), (b, b), (a, h), (b, h)]
        ]
        f = np.clip((ab * bh - bb * ah) / (aa * bb - ab * ab).clip(1.0e-9), 0.0, 1.0)
        g = np.clip((ab * f + bh) / bb, 0.0, 1.0)
        f = np.clip((ab * g - ah) / aa, 0.0, 1.0)
        direction = h + f[:, None] * a - g[:, None] * b
        depth = np.linalg.norm(direction, axis=1)
        limit = 0.49 + (1.0 - f) * rad[l] + f * rad[l + 1] + (1.0 - g) * rad[r] + g * rad[r + 1]
        use = depth < limit
        if not use.any():
            break
        force = unit(direction) * np.where(use, limit - depth, 0.0)[:, None]
        coeff = np.zeros_like(center)
        for index, scale in [(l, 1.0 - f), (l + 1, f), (r, g - 1.0), (r + 1, -g)]:
            np.add.at(coeff, index[use], (force * scale[:, None])[use])
        coeff /= np.maximum(1, np.linalg.norm(coeff, axis=1, keepdims=True) * 1.75)
        center += 0.74 * coeff
        center[seg] += 0.136 * coeff[seg + 1]
        center[seg + 1] += 0.136 * coeff[seg]
    orient(base, count, center)
    for n in [15, 28]:
        g = np.where(count == n)[0]
        s = ids[g, None] + np.arange(n)
        paths = center[s]
        p[s] = ribbons(
            old[s].reshape(-1, 3),
            paths,
            rad[s].max(1) / np.linalg.norm(old[s] - base[s][:, :, None, :], axis=3).max((1, 2)),
        ).reshape(-1, n, 4, 3)
        rings = p[s]
        tangent = unit(np.gradient(paths, axis=1))
        target = rings - paths[:, :, None, :]
        sizes = np.linalg.norm(target, axis=-1)
        a = unit(target[:, :, 0])
        b = unit(target[:, :, 1])
        normal = tangent
        side = np.sign((np.cross(a, b) * normal).sum(-1))
        # Use the local tangent to carry the four points of a ring.
        for _ in range(4):
            a = unit(
                a * 0.66
                + 0.17 * np.concatenate([a[:, :1], a[:, :-1]], 1)
                + 0.17 * np.concatenate([a[:, 1:], a[:, -1:]], 1)
            )
            a = unit(a - normal * (a * normal).sum(-1, keepdims=True))
        b = np.cross(normal, a) * side[:, :, None]
        d = np.stack((a, b, -a, -b), 2)
        p[s] = paths[:, :, None] + d * sizes[:, :, :, None]
