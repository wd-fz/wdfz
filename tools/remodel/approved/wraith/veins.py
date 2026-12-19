"""A lifted edge on the cracks already present in the temple study."""

import numpy as np
from meshutil import vertex_normals
from pupils.shape import bell, bvh, delivered, ease, normal, self_hits, unit

# Coordinates of branches on the 1024 px skin study. One narrow
# jet-black rim follows the most legible cracks, fading at each tip.
LINES = [
    (
        25,
        0.47,
        [
            (490, 328),
            (503, 344),
            (519, 349),
            (531, 373),
            (543, 385),
            (550, 392),
            (553, 401),
            (563, 413),
            (575, 428),
            (588, 437),
            (601, 458),
            (613, 463),
        ],
    ),
    (
        15,
        0.50,
        [(601, 460), (594, 483), (587, 505), (578, 501), (570, 513), (559, 537), (547, 560)],
    ),
    (8, 0.34, [(585, 506), (589, 517), (595, 541), (594, 559)]),
    (8, 0.26, [(571, 503), (564, 515), (551, 517), (542, 526), (530, 531)]),
    (9, 0.32, [(576, 498), (577, 485), (580, 477), (588, 440)]),
    (8, 0.30, [(573, 430), (565, 438), (556, 446), (549, 449)]),
    (6, 0.27, [(566, 411), (571, 398), (572, 387)]),
    (10, 0.25, [(519, 345), (523, 334), (532, 330), (534, 314), (540, 304)]),
    (7, 0.23, [(587, 503), (581, 491), (574, 489), (565, 487), (556, 478)]),
    (11, 0.28, [(539, 388), (534, 397), (529, 418), (513, 425)]),
    (11, 0.27, [(224, 491), (235, 499), (251, 502), (258, 513), (268, 519), (281, 534)]),
    (9, 0.26, [(205, 503), (217, 517), (226, 522), (233, 539), (229, 558)]),
    (8, 0.25, [(260, 518), (250, 524), (235, 525), (227, 523)]),
    (8, 0.24, [(548, 386), (562, 382), (573, 391), (578, 395)]),
]


def stroke(path, count, width, skin, k):
    from mathutils import Vector

    pts = np.asarray(path, float)
    d = np.r_[0.0, np.linalg.norm(np.diff(pts, axis=0), axis=1).cumsum()]
    s = np.linspace(0.0, 1.0, count)
    u, v = (np.interp(s * d[-1], d, p) for p in pts.T)
    x = (384.0 - u) / 3.15
    y = (573.0 - v) / 2.687
    a = abs(x) - 32.0
    h = y - 46.2 - 0.137 * a - 0.34 * np.sign(x)
    y += 0.38 * a * bell(h, 0.0, 23.0) * bell(a, 0.0, 19.0) / 2.687
    xy = np.c_[x, y]
    across = unit(np.gradient(xy, axis=0))[:, ::-1] * [1.0, -1.0]
    w = (
        width
        * (0.4 + 0.60 * np.sin(s * 17.0 + k) ** 2)
        * (0.26 + 0.74 * ease(np.minimum(s, 1.0 - s) / 0.19))
    )
    rim = (
        xy[:, None, :]
        + across[:, None, :] * w[:, None, None] * np.array([-1.0, 0.0, 1.0])[None, :, None]
    )
    q = rim.reshape(-1, 2)
    z = []
    for a, b in q:
        hit = skin.ray_cast(Vector((a, b, -162.0)), Vector((0.0, 0.0, 1.0)), 152.0)[-1]
        if hit is None:
            return
        z.append(hit - 162.0)
    p = np.c_[q, z]
    col = np.arange(count * 3).reshape(-1, 3)[:-1, :-1].ravel()
    t = np.vstack([np.c_[col, col + 3, col + 1], np.c_[col + 1, col + 3, col + 4]])
    # Check outward orientation after projection onto the cheek.
    if normal(p, t)[:, 2].mean() > 0.0:
        t = t[:, ::-1]
    p[:, 2] -= np.tile([0.034, 0.004, 0.052], count)
    return p, t


def lines(v, t, panels):
    skin = bvh(v, t)
    other = [skin, *[bvh(q.reshape(-1, 3), f) for q, f in panels]]
    coords = []
    faces = []
    for k, (count, width, path) in enumerate(LINES):
        for w in [width, width * 0.70, width * 0.48]:
            data = stroke(path, count, w, skin, k)
            if data is None:
                break
            p, f = data
            for step in range(16):
                a = delivered(p - [0.0, 0.0, 0.027 + step * 0.034])
                obj = bvh(a, f)
                # The cheek compresses on import while the slim strips do not.
                # Test a second time with the strip 20 microns closer to the skin.
                if skin.overlap(bvh(a + [0.0, 0.0, 0.020], f)):
                    continue
                if any(obj.overlap(b) for b in other):
                    continue
                if len(self_hits(a, f)):
                    continue
                if (normal(a, f) * unit(vertex_normals(a, f)[f].mean(1))).sum(1).min() < 0.28:
                    continue
                faces.append(f + sum(map(len, coords)))
                coords.append(a)
                other.append(obj)
                break
            else:
                continue
            break
    if len(coords) != len(LINES):
        raise ValueError("missing crack branch")
    return np.vstack(coords), np.vstack(faces)
