"""Hand topology, from a single wrist ring through the five separate nail beds."""

import numpy as np
from meshutil import vertex_normals
from pupils.shape import bell, ease, unit
from scipy.interpolate import PchipInterpolator


def rim(width, height):
    return np.vstack(
        [
            np.c_[np.arange(width), np.zeros(width)],
            np.c_[np.full(height, width), np.arange(height)],
            np.c_[np.arange(width, 0, -1), np.full(width, height)],
            np.c_[np.zeros(height), np.arange(height, 0, -1)],
        ]
    ).astype(int)


def palm():
    # Each interval between two metacarpal heads owns four columns.
    # Three shared cross-edges form the webs at the knuckles.
    profile = np.array(
        [
            (1009, 234, -22, 31, 26),
            (987, 234, -25, 31, 24),
            (973, 234, -27, 32, 23),
            (962, 234, -28, 33, 22),
            (950, 234, -29, 36, 23),
            (937, 234, -30, 39, 23),
            (924, 234, -31, 41, 21),
            (911, 234, -31, 42, 19),
            (899, 234, -31, 43, 17),
            (891, 234, -31, 43, 16),
            (884, 234, -31, 43, 14),
        ]
    )
    y, cx, cz, r, d = profile.T[:, :, None, None]
    a = np.linspace(-1.0, 1.0, 17)[None, :, None]
    h = np.linspace(1.0, -1.0, 4)[None, None, :]
    arch = ease((983.0 - y) / 83.0)
    narrow = np.abs(a)
    z = a * r * (1.0 + (0.068 + 0.12 * (1.0 - arch)) * (1.0 - a * a))
    z = z - a * h * h * (3.0 + 4.0 * (1.0 - arch)) * narrow**6
    x = h * d * (1.0 - (0.39 - 0.12 * arch) * narrow**3) * (1.0 + 0.144 * (1.0 - h * h))
    x += 2.41 * arch * (1.0 - a * a)
    # Thenar pad, thumb saddle, and four separate extensor tendons.
    x -= bell(a, -0.6, 0.29) * bell(y, 936.0, 23.0) * ease((0.6 - h) / 1.6) * 3.3
    x -= bell(a, 0.69, 0.24) * bell(y, 927.0, 22.0) * ease((0.6 - h) / 1.6) * 1.52
    knuckle = np.cos(4.0 * np.pi * a + np.pi)
    x += (
        np.maximum(0.0, h)
        * knuckle
        * ease((978.0 - y) / 45.0)
        * (1.68 + 2.32 * bell(y, 897.0, 9.0))
    )
    x += np.maximum(0.0, h) * bell(y, 899.0, 8.31) * (1.37 + 0.48 * knuckle)
    x -= np.maximum(0.0, h) * bell(y, 913.0, 13.0) * bell(a, 0.29, 0.31) * 1.72
    x += np.maximum(0.0, h) * bell(y, 955.0, 8.25) * bell(a, 0.69, 0.23) * 2.4
    y = y + arch * (
        10.7 * ease((a - 0.15) / 0.89) + 3.0 * bell(a, -0.8, 0.28) + 2.21 * (-h) - 1.45 * knuckle
    )
    # Inward slope from the ulnar styloid to the base of the thumb.
    return np.stack([cx + x + 0.112 * z, y, cz + z - 0.112 * x], axis=-1)


def root():
    q = palm()
    end = len(q) - 1
    ring = rim(16, 3)
    i, j = ring.T
    ids = np.arange(np.prod(q.shape[:3])).reshape(q.shape[:3])
    outline = ids[:, i, j]
    a = outline[:-1].ravel()
    b = outline[1:].ravel()
    c = np.roll(outline, -1, axis=1)[:-1].ravel()
    d = np.roll(outline, -1, axis=1)[1:].ravel()
    t = np.vstack([np.c_[a, b, c], np.c_[b, d, c]])
    # Keep the opening on the volar side, well below the cuff.
    edge = ids[4:8, 1:6, 3]
    t = t[~np.isin(t, edge).all(1)]
    digits = []
    for k in range(4):
        i, j = rim(4, 3).T
        digits.append(ids[end, i + 4 * k, j])
    i, j = rim(4, 3).T
    digits.append(edge[j, 4 - i])
    return q.reshape(-1, 3), t[:, ::-1], digits, outline


def pose(k, o):
    # Tip centre paths measured along the knuckle, middle and terminal joints.
    if k == 4:
        t = np.array([0.0, 0.145, 0.333, 0.51, 0.68, 0.79, 1.0])
        p = np.array(
            [
                o,
                [204.4, 931.0, -57.0],
                [200.0, 920.0, -63.0],
                [197.0, 907.0, -68.0],
                [195.0, 894.0, -72.0],
                [195.0, 885.0, -75.0],
                [197.5, 868.0, -78.0],
            ]
        )
    else:
        t = np.array([0.0, 0.15, 0.396, 0.51, 0.704, 0.79, 1.0])
        y = [74.0, 82.0, 77.0, 63.0][k]
        reach = [32.0, 37.0, 41.0, 38.0][k]
        s = np.array([0.0, 0.038, 0.161, 0.237, 0.469, 0.616, 1.0])
        h = np.array([0.0, 0.15, 0.396, 0.507, 0.679, 0.741, 0.88])
        dz = [-4.2, -0.53, -1.0, -0.92][k]
        p = o + np.c_[-reach * s, -y * h, t * dz]
    return PchipInterpolator(t, p, axis=0)


def frames(p, t, k):
    # Transport the nail direction around each bend without an Euler pole.
    axis = np.array([0.0, 1.0, 0.0]) if k == 4 else np.array([1.0, 0.0, -0.112])
    d = unit(p.derivative()(t))
    b = unit(np.cross(d, axis))
    a = np.cross(b, d)
    if k == 4:
        # As the thumb opposes the palm, its nail turns anteriorly.
        # Transport from the transverse to the vertical phalanx.
        a = []
        s = np.array([0.0, 1.0, 0.0])
        for r in d:
            s = unit(s - r * np.dot(r, s))
            a.append(s)
        a = np.stack(a)
        b = np.cross(d, a)
        roll = ease((t - 0.22) / 0.56) * 0.81
        r = np.cos(roll[:, None])
        s = np.sin(roll[:, None])
        a, b = r * a + s * b, r * b - s * a
    return a, b


def finger(palm, k, path=pose):
    o = palm.mean(0)
    p = path(k, o)
    t = np.array(
        [0.08, 0.19, 0.321, 0.399, 0.467, 0.565, 0.656, 0.722, 0.786, 0.846, 0.91, 0.962, 0.991]
    )
    if k in [1, 4]:
        t = np.sort(np.r_[t, 0.249])
    a, b = frames(p, t, k)
    t = t[:, None]
    theta = (np.arange(14)[None, :] - 2.0) * np.pi / 7.0
    c = np.cos(theta)
    s = np.sin(theta)
    scale = [1.0, 1.033, 0.968, 0.857, 1.18][k]
    swell = 1.57 * bell(t, 0.416, 0.057) + 1.05 * bell(t, 0.73, 0.041)
    d = scale * (
        9.65 - 2.34 * t + 2.01 * bell(t, 0.001, 0.19) + swell + 0.52 * bell(t, 0.881, 0.086)
    )
    w = scale * (9.13 - 1.37 * t + 0.62 * swell)
    taper = 1.0 - 0.48 * ease((t - 0.906) / 0.091)
    # The nail bed is flatter than the pulp on the facing side.
    nail = bell(t, 0.89, 0.091) * ease((c - 0.34) / 0.61)
    x = d * c * (1.0 + 0.144 * (1.0 - c * c))
    x -= 0.52 * nail
    z = w * s * (1.0 + 0.036 * (1.0 - s * s))
    xyz = (
        p(t.ravel())[:, None, :]
        + (a[:, None, :] * x[:, :, None] + b[:, None, :] * z[:, :, None]) * taper[:, :, None]
    )
    xyz[0] += 0.39 * ((palm - o) - (xyz[0] - p(t[0, 0])))
    return xyz, p(1.014)


def hand(shape=finger):
    v, t, roots, outline = root()
    points = [v]
    tris = [t]
    cylinders = []
    for k, edge in enumerate(roots):
        xyz, tip = shape(v[edge], k)
        start = sum(map(len, points))
        verts = xyz.reshape(-1, 3)
        ids = np.arange(start, start + len(verts)).reshape(-1, 14)
        panel = np.vstack([edge, ids])
        a = panel[:-1].ravel()
        b = panel[1:].ravel()
        c = np.roll(panel, -1, axis=1)[:-1].ravel()
        d = np.roll(panel, -1, axis=1)[1:].ravel()
        end = start + len(verts)
        tri = np.vstack(
            [np.c_[a, c, b], np.c_[b, c, d], np.c_[ids[-1], np.roll(ids[-1], -1), np.full(14, end)]]
        )
        tris.append(tri)
        points.extend([verts, tip[None, :]])
        cylinders.append((panel, end))
    q = np.vstack(points)
    t = np.vstack(tris)
    relax(q, t, cylinders, outline)
    q[:, 0] -= 8.0
    return q, t, cylinders, outline


def relax(q, t, cylinders, outline):
    from pupils.shape import gentle

    w = np.zeros(len(q))
    w[outline[-2:]] = 0.234
    for k, (r, _) in enumerate(cylinders):
        w[r[:2]] = 0.28
        if k == 4:
            w[r[:5]] = np.array([0.62, 0.71, 0.69, 0.59, 0.32])[:, None]
    gentle(t, q, w, 9)


def weights(v):
    x, y, z = v.T
    j = np.where(x[:, None] > 0.0, [7, 8, 9, 0], [16, 17, 18, 0])
    knuckle = ease((919.0 - y) / 54.0)
    thumb = ease((-z - 58.0) / 19.0) * ease((216.0 - abs(x)) / 16.0) * ease((y - 859.0) / 16.0)
    knuckle *= 1.0 - 0.86 * thumb
    wrist = ease((y - 931.0) / 69.0)
    return j, np.c_[wrist, 1.0 - wrist - knuckle, knuckle, np.zeros(len(v))]


def charts(shape=finger):
    v, t, cylinders, outline = hand(shape)
    groups = []
    angle = np.empty(len(v))
    along = np.empty(len(v))
    # One UV cut inside the hand. Do not split normals at the seams.
    ids = np.roll(outline, -18, axis=1)
    angle[ids] = np.arange(ids.shape[1]) / ids.shape[1]
    along[ids] = np.linspace(0.0, 1.0, len(ids))[:, None]
    groups.append((t[:736].copy(), -1, 4.0, 188.0, 4.0, 90.0, ids, None))
    cursor = 736
    for k, (panel, end) in enumerate(cylinders):
        count = 2 * 14 * (len(panel) - 1) + 14
        x0 = 3.6 + k * 37.6
        groups.append(
            (
                t[cursor : cursor + count].copy(),
                k,
                x0,
                x0 + 33.0,
                96.0,
                188.0,
                np.roll(panel, -9, axis=1),
                end,
            )
        )
        cursor += count
    assert cursor == len(t)
    all_i = []
    all_t = []
    all_u = []
    all_d = []
    for f, k, x0, x1, y0, y1, h, tip in groups:
        if tip is not None:
            angle[h] = np.arange(14) / 14.0
            t1 = np.array(
                [
                    0.0,
                    0.08,
                    0.19,
                    0.321,
                    0.399,
                    0.467,
                    0.565,
                    0.656,
                    0.722,
                    0.786,
                    0.846,
                    0.91,
                    0.962,
                    0.991,
                ]
            )
            if len(h) > 14:
                t1 = np.sort(np.r_[t1, 0.249])
            along[h] = (t1 / 0.991 * 0.964)[:, None]
            angle[tip] = 0.5
            along[tip] = 1.0
        seam = (np.ptp(angle[f], axis=1) > 0.62)[:, None] & (angle[f] < 0.01)
        u, g = np.unique(f + seam * len(v), return_inverse=True)
        i = u % len(v)
        a = angle[i] + (u >= len(v))
        b = along[i]
        tex = np.c_[x0 + (x1 - x0) * a, y0 + (y1 - y0) * b]
        all_t.append(g.reshape(-1, 3) + sum(map(len, all_i)))
        all_i.append(i)
        all_u.append(tex)
        all_d.append(np.c_[a, b, np.full(len(a), k)])
    idx = np.hstack(all_i)
    return (
        v[idx],
        np.vstack(all_t),
        np.vstack(all_u) / 192.0,
        vertex_normals(v, t)[idx],
        np.vstack(all_d),
    )


def install(p):
    from . import chart

    q, t, uv, n, data = charts()
    v = np.vstack([q, q * [-1.0, 1.0, 1.0]])
    f = np.vstack([t, t[:, ::-1] + len(q)])
    chart.install(p, v, f, np.vstack([uv, uv]), np.vstack([n, n * [-1.0, 1.0, 1.0]]))
    p["JOINTS_0"], p["WEIGHTS_0"] = weights(v)
    return data
