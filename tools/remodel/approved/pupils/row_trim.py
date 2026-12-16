"""Closed sleeve linings and fitted zipper tapes for the seated uniforms."""

import numpy as np
from finish_mesh import unit
from meshutil import vertex_normals, weld

from .row_pose import Part
from .zipper import sample, tube


def rim(part, side=0):
    v, t, back = weld(part.v, part.t, 0.001)
    edges = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])
    _, idx, count = np.unique(np.sort(edges), axis=0, return_counts=True, return_index=True)
    arc = dict(edges[idx[count == 1]])
    while arc:
        key = next(iter(arc))
        ring = []
        while key in arc:
            ring.append(key)
            key = arc.pop(key)
        if key != ring[0]:
            raise ValueError("Unclosed garment edge")
        x, y, z = v[ring].mean(0)
        neck = side == 0 and len(ring) > 30 and v[ring, 1].min() > 1040 and v[ring, 1].max() < 1156
        if neck or (y > 750 and z < -240 and x * side > 100):
            return v[ring], np.unique(back, return_index=True)[1][ring]
    raise ValueError("Missing garment edge")


def bridge(first, last, x, y):
    """Stitch loops in angular order, even with different edge counts."""
    u = np.r_[x[1:], x[0] + 2 * np.pi]
    v = np.r_[y[1:], y[0] + 2 * np.pi]
    i = j = 0
    m = len(first)
    n = len(last)
    f = []
    while i < m or j < n:
        a = first[i % m]
        b = last[j % n]
        if j >= n or (i < m and u[i] < v[j]):
            i += 1
            f.append((first[i % m], a, b))
        else:
            j += 1
            f.append((a, b, last[j % n]))
    return f


def lining(coat, hands, side, boy):
    """Turn two loops of navy cloth back from the cuff to the arm. Reuse the
    exact boundary positions, separate the inner normals and darken the recess.
    """
    a, idx = rim(coat, side)
    b = rim(hands, side)[0][::-1]
    o = a.mean(0)
    p = b.mean(0)
    w = unit(p - o)
    u = unit(np.cross([0.0, 1.0, 0.0], w))
    v = np.cross(w, u)

    def angular(loop):
        q = loop - loop.mean(0)
        theta = np.unwrap(np.arctan2(q @ v, q @ u))
        if np.any(np.diff(theta) <= 0):
            raise ValueError("Unexpected fold on cuff boundary")
        return theta

    theta = angular(a)
    shift = np.argmin(abs(np.exp(1j * angular(b)) - np.exp(1j * theta[0])))
    b = np.roll(b, -shift, axis=0)
    phi = angular(b)
    phi += (theta[0] - phi[0] + np.pi) // (2 * np.pi) * (2 * np.pi)
    fold = o + 16.0 * w + (a - o) * (0.76 if boy else 0.84)
    turn = p - 4.0 * w + (b - p) * 1.105
    verts = np.vstack([a, fold, turn, b])
    shade = np.repeat([0.80, 0.32, 0.13, 0.10], [len(a), len(a), len(b), len(b)])
    cuff = np.arange(len(a))
    near = cuff + len(a)
    far = np.arange(len(b)) + 2 * len(a)
    faces = bridge(cuff, near, theta, theta)
    faces += bridge(near, far, theta, phi)
    faces += bridge(far, far + len(b), phi, phi)
    t = np.array(faces)
    uc = coat.uv[idx]
    center = uc.mean(0)
    circle = np.c_[np.cos(phi), np.sin(phi)]
    uv = np.vstack(
        [uc, center + 0.8 * (uc - center), center + 0.008 * circle, center + 0.006 * circle]
    )
    return Part(coat.mat, verts, t, unit(vertex_normals(verts, t)), uv, shade)


def corner(line, count):
    """Retain endpoints. Refine each span in order of maximum chord error."""
    ids = np.arange(len(line))
    keep = [0, len(line) - 1]
    while len(keep) < count:
        used = np.sort(keep)
        right = np.searchsorted(used, ids).clip(1, None)
        upper, lower = used[right], used[right - 1]
        h = (ids - lower) / (upper - lower)
        v = line[lower] + h[:, None] * (line[upper] - line[lower])
        err = np.linalg.norm(line - v, axis=1)
        err[used] = -1.0
        keep.append(np.argmax(err))
    return np.sort(keep)


def quads(strips, inward=False):
    a = strips[:, :-1]
    d = strips[:, 1:]
    b = np.roll(a, -1, axis=2)
    c = np.roll(d, -1, axis=2)
    t = np.stack([np.stack([a, b, c], -1), np.stack([a, c, d], -1)], -2).reshape(-1, 3)
    return t[:, ::-1] if inward else t


def tape(s, coat):
    """Fit a flattened tube around each tape. Sample all four corners on the
    simplified suit in the actual sitting pose, including the abdominal fold.
    """
    path = s.v.reshape(2, 149, 6, 3).mean(2)
    v = coat.v
    t = coat.t
    t = t[(v[t, 2].max(1) < -60) & (v[t, 0].min(1) < 20) & (v[t, 0].max(1) > -20)]
    path[:, :, 2] = sample(v, t, path[:, :, :2].reshape(-1, 2))[0].reshape(2, -1)
    blocks = []
    uv = []
    normals = []
    radius = np.array([1.46, 1.03, 0.78])
    for i, line in enumerate(path):
        j = corner(line, 36)
        rail = line[j]
        r = tube(rail, 4, 1.0).reshape(-1, 4, 3) - rail[:, None]
        sec = rail[:, None] + r * radius
        z, _, _ = sample(v, t, sec[:, :, :2].reshape(-1, 2))
        nearest = (sec[:, :, 2] - z.reshape(-1, 4)).max(1)
        sec[:, :, 2] -= (nearest + 0.49)[:, None]
        blocks.append(sec.reshape(-1, 3))
        normals.append(unit(r / radius).reshape(-1, 3))
        uv.append(s.uv[(i * 894 + 6 * j[:, None] + [0, 1, 3, 4]).ravel()])
    faces = quads(np.arange(2 * 36 * 4).reshape(2, 36, 4))
    return Part(s.mat, np.vstack(blocks), faces, np.vstack(normals), np.vstack(uv))
