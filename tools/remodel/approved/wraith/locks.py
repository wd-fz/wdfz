"""Tapered, folded clumps with independent sweeps and anchored fine strands."""

import numpy as np
from meshutil import vertex_normals
from pupils.shape import bvh, delivered, ease, normal, self_hits, unit
from scipy.interpolate import CubicSpline
from scipy.ndimage import gaussian_filter1d

from .parting import guides

C = np.array([0.0, 59.0, 6.0])


def rail(path, rng, s, spread):
    path = np.asarray(path, float)
    d = np.r_[0.0, np.linalg.norm(np.diff(path, axis=0), axis=1).cumsum()]
    p = CubicSpline(d / d[-1], path, bc_type="natural")(s)
    side = unit(np.cross(p - C, np.gradient(p, axis=0)))
    phase = rng.uniform(0.0, 6.283)
    freq = rng.uniform(7.0, 15.0)
    wriggle = rng.uniform(1.1, 3.6) * np.cos(s * freq + phase)
    bias = rng.uniform(-spread, spread, 2)
    u = (1.0 - s) * bias[0] + s * bias[1] + wriggle
    return p + side * u[:, None]


def trace(p, meshes):
    from mathutils import Vector

    rho = np.linalg.norm(p - C, axis=1)
    axis = unit(p - C)
    radii = []
    for k, a in enumerate(axis):
        ray = Vector(a)
        start = Vector(C) + ray * 204.0
        hits = [m.ray_cast(start, -ray, 195.0)[3] for m in meshes]
        if k == 0 and hits[0] is None:
            return
        radii.append(max((204.0 - x for x in hits if x is not None), default=0.0))
    return rho, np.array(radii), axis


def frame(p, radial, psi):
    along = unit(np.gradient(p, axis=0))
    side = unit(np.cross(along, radial))
    outward = unit(np.cross(side, along))
    c = np.cos(psi)[:, None]
    s = np.sin(psi)[:, None]
    return unit(side * c + s * outward), unit(outward * c - s * side)


def tube(count, n):
    a = np.arange(count * n).reshape(count, n)
    b = np.roll(a, -1, axis=1)

    def tri(x, y, z):
        return np.stack([x, y, z], axis=2).reshape(-1, 3)

    return np.vstack([tri(a[:-1], b[:-1], a[1:]), tri(b[:-1], b[1:], a[1:])])[:, ::-1]


def clump(guide, style, rng, mesh, attempt, soften=None):
    width, lift, *path = guide
    n, spokes, spread, radius, height = style
    t = np.linspace(0.0, 1.0, n)
    if spokes == 3 and attempt % 2 == 0:
        if len(path) > 3:
            path = path[1:]
        elif rng.uniform() < 0.68:
            path = path[:-1]
    p = rail(path, rng, t, spread)
    if attempt > 3:
        p += rng.uniform(-10.0, 10.0, (2, 3)).T.dot([1.0 - t, t]).T
    hit = trace(p, mesh)
    if hit is None:
        return
    dist, floor, axis = hit
    # Ease off the cap at a shallow angle. Profile along a clump is
    # flattened at the root with an alternating twist towards the end.
    wet = radius * width * rng.uniform(0.65, 1.03)
    crown = ease((axis[:, 1] - 0.68) / 0.31)
    r = wet * (0.18 + 0.91 * ease(t / 0.36)) * (1.0 - 0.965 * t**1.96)
    # Compressed coordinates span about 4 microns per step on this head.
    # Keep even the last triangular section at least six steps in radius.
    r = np.maximum(r, 0.026 if spokes == 3 else 0.048)
    r[0] = min(0.16, r[0])
    depth = r * rng.uniform(*({3: (0.87, 1.0), 4: (0.5, 0.76), 5: (0.29, 0.44)}[spokes]))
    phi = rng.uniform(-np.pi, np.pi)
    offset = (lift + height + rng.uniform(-1.0, 3.4)) * np.sin(np.pi * t) ** 0.77
    rad = floor + offset + depth + 1.2 + (0.86 * np.cos(13.0 * t + phi) + 1.5) * t
    rad += np.minimum(12.0, np.maximum(0.0, dist - rad)) * ease((t - 0.36) / 0.53)
    edge = gaussian_filter1d(rad, 0.8, mode="nearest")
    rad = np.maximum(edge, floor + depth + 1.62)
    rad[0] = floor[0] + 0.23 + depth[0]
    rad[1] = max(rad[1], floor[1] + depth[1] + 2.8)
    tip = ease((t - 0.61) / 0.39) * rng.uniform(-2.0, 16.0)
    side = 1.0 - ease((-axis[:, 2] - 0.68) / 0.29)
    if spokes == 3:
        tip = ease((t - 0.50) / 0.50) * rng.uniform(-3.0, 23.0)
        tip += np.sin(9.0 * t) * ease((t - 0.1) / 0.6) * rng.uniform(0.2, 3.2)
    rad += tip * (0.28 + 0.72 * side)
    rad -= crown * np.maximum(0.0, rad - 128.0) * 0.32
    q = C + axis * rad[:, None]
    if np.abs(q[:, 0]).max() > 116.0 or q[:, 1].max() > 197.0:
        return
    if soften is not None:
        q, depth = soften(q, depth, spokes)
    psi = np.sin(5.0 * t + phi) * rng.uniform(0.13, 0.43)
    side, up = frame(q, axis, psi)
    angle = np.arange(spokes) * np.pi * 2.0 / spokes
    ring = (
        q[:, None, :]
        + (r[:, None] * side)[:, None, :] * np.cos(angle)[None, :, None]
        + (depth[:, None] * up)[:, None, :] * np.sin(angle)[None, :, None]
    )
    f = tube(n, spokes)
    return delivered(ring.reshape(-1, 3)), f


def clearance(v, t, spokes):
    # Check a slightly thicker tube. The neighbouring surface gets its own
    # quantization grid when Godot packs each imported material.
    rings = v.reshape(-1, spokes, 3)
    outward = unit(rings - rings.mean(axis=1, keepdims=True))
    return bvh((rings + 0.024 * outward).reshape(-1, 3), t)


def dress(mesh, panels, v, t):
    return layers(mesh, panels, v, t, guides(), 121625, (48, 78, 169, 110))


def layers(mesh, panels, v, t, paths, seed, limits, weight=(1.,1.,1.,1.), soften=None, style_lock=None):
    hair, faces = mesh[:2]
    heads = [bvh(hair, faces), bvh(v, t)] + [bvh(p.reshape(-1, 3), f) for p, f in panels]
    blocks = heads.copy()
    rng = np.random.default_rng(seed)
    out = []
    for style in [
        (11, 4, 6.0, 0.62, -2.7),
        (9, 4, 11.0, 0.291, 0.4),
        (8, 3, 15.0, 0.109, 4.9),
        (7, 3, 21.0, 0.063, 8.4),
    ]:
        style = (*style[:3], style[3] * weight[len(out)], style[4])
        verts = []
        tris = []
        vis = []
        order = np.arange(len(paths))
        if len(out) > 0:
            order = rng.permutation(order)
        if len(out) >= 2:
            order = np.r_[order, rng.permutation(order), rng.permutation(order)]
        limit = limits[len(out)]
        for idx in order:
            g = paths[idx]
            if len(vis) >= limit:
                break
            for hit in range(14):
                data = clump(g, style, rng, heads, hit, soften)
                if data is None:
                    continue
                u, f = data
                if style_lock is not None:
                    style_lock(u, len(out), len(vis))
                obj = bvh(u, f)
                padding = clearance(u, f, style[1])
                if any(b.overlap(obj) or b.overlap(padding) for b in blocks):
                    continue
                if (normal(u, f) * unit(vertex_normals(u, f)[f].mean(1))).sum(1).min() < 0.16:
                    continue
                if len(self_hits(u, f)):
                    continue
                blocks.append(obj)
                vis.append(idx)
                tris.append(f + sum(map(len, verts)))
                verts.append(u)
                break
        if len(vis) != limit:
            raise ValueError(f"only {len(vis)} of {limit} hair guides clear on layer {len(out)}")
        out.append((np.vstack(verts), np.vstack(tris)))
    return out
