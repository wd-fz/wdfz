"""Contour and animate the healed skin, sneering mouth and cataract portraits."""

import numpy as np
from pane import visage
from pupils.shape import bell, ease


def field(q, role):
    x, y, z = q.T
    a = abs(x)
    r = np.sign(x)
    front = ease((10.0 - z) / 46.0)
    face = ease((-z - 36.0) / 27.0)
    # Keep the face broad below the temple. The open jaw can rotate under
    # the ear, above the collar, without drawing the neck inwards.
    cheek = front * bell(y, -18.0, 43.0) * ease((a - 23.0) / 36.0)
    low = front * ease((26.0 - y) / 92.0)
    jaw = low * ease((61.0 - a) / 33.0)
    W = x * (1.027 + 0.092 * cheek + 0.053 * jaw)
    H = y - 16.76 * low - 2.74 * front * bell(y, 3.4, 15.0)
    D = z - 3.46 * jaw - 1.56 * cheek
    sweep = bell(y, -49.0, 26.0) * bell(z, -36.0, 16.0) * ease((a - 21.0) / 14.0)
    W += r * (
        4.5 * sweep - 4.9 * bell(y, -55.0, 17.0) * bell(z, -59.0, 19.0) * ease((a - 18.0) / 18.0)
    )
    chin = bell(y, -56.8, 13.0) * ease((-z - 48.0) / 24.0) * ease((41.0 - a) / 19.0)
    H -= chin * 3.71
    D += 0.91 * chin
    # Dropped inner brow and the high, damaged eye. Treat each side of
    # the orbit as a whole so the globe stays seated below both lids.
    eye = front * bell(y, 38.0, 18.3) * bell(a, 31.0, 21.0)
    arch = front * bell(y, 52.0, 11.3) * bell(a, 24.0, 20.0)
    wing = face * bell(y, 1.4, 9.31) * bell(a, 12.83, 6.89)
    if role == "wide":
        H += eye * (-2.1 + 0.167 * (a - 31.0) - r * 0.21) - arch * 4.2
        D -= arch * 3.0 + 3.0 * wing
        W += 1.45 * r * wing
    elif role == "offset":
        H += eye * (1.02 - 1.64 * r + 0.016 * (a - 31.0)) + 1.72 * arch
        W -= 0.81 * eye
        D += 1.11 * arch
        W -= 0.61 * r * wing
    else:
        H += eye * (0.12 + 0.073 * (a - 31.0)) - 0.91 * arch
        D -= arch * 1.86
        D += 5.34 * face * bell(a, 0.3, 15.34) * bell(y, 4.0, 9.42)
    if role != "mouthless":
        # A crooked sneer versus a slack, almost closed mouth. Bring the
        # corners down in a broad field, leaving the wet line continuous.
        g = face * ease((55.0 - a) / 20.0) * ease((31.0 - abs(y + 25.0)) / 14.0)
        mid = visage.line(x, True) + 3.53
        h = y - mid
        if role == "wide":
            H += g * (
                0.71
                - 0.112 * x
                - 0.0103 * x * x
                - 0.244 * h
                - 1.53 * bell(x, 8.0, 7.0)
                + 2.14 * bell(x, -14.0, 5.3)
            )
            D += 1.61 * g * bell(h, 0.24, 12.0)
            W += g * x * 0.031
        else:
            H += g * (-0.19 + 0.054 * x - 0.0148 * x * x - 0.722 * h * bell(h, 0.0, 13.0))
            W -= g * x * 0.176
            D += 2.1 * g
        # Recess the oral opening without compressing the two tooth rows.
        gate = ease((-z - 86.0 + 0.014 * x * x) / 9.0)
        H -= gate * g * h * bell(h, 0.0, 10.0) * (0.369 if role == "offset" else 0.043)
    return np.c_[W, H, D]


def flex(v, role):
    x, y, z = v.T
    if role == "mouthless":
        return np.zeros(len(v))
    # Vary the skinning around the inside of the lips. The jaw hinge is
    # at the back of the palate. Follow the neck only at its front edge.
    h = y - visage.line(x, True) - 3.53
    outer = ease((-14.0 - y) / 34.0) * ease((-z + 4.0) / 42.0) * ease((y + 115.0) / 38.0)
    mouth = (
        ease((54.0 - abs(x)) / 21.0)
        * ease((-z - 34.0) / 29.0)
        * ease((34.0 - abs(y + 26.0)) / 13.0)
    )
    lips = ease(0.42 - h / 8.1)
    return 0.78 * (outer + (lips - outer) * mouth)


def heal(d):
    v, t, ring = d["v"], d["t"], d["ring"]
    # Remove the lips, interior and teeth, close the perimeter with
    # a smooth concentric patch. All visible cracks sit on this skin.
    from meshutil import weld
    from pupils.shape import gentle
    from wraith.chart import divide, fit, orient, planar

    subset = t[(ring[t] <= 2.0).all(1)]
    keep, f = np.unique(subset, return_inverse=True)
    v, t, idx = weld(v[keep], f.reshape(-1, 3), 0.00021)
    k = ring[keep]
    base = np.unique(idx[k == 2])
    e = t[:, [1, 2, 0]]
    edges = np.stack([t, e], axis=-1).reshape(-1, 2)
    keys, ids, count = np.unique(
        np.sort(edges, axis=-1), axis=0, return_counts=True, return_index=True
    )
    seam = edges[ids[(count == 1) & np.isin(keys, base).all(1)]]
    seq = dict(seam)
    loop = [base[0]]
    while len(loop) < len(base):
        loop.append(seq[loop[-1]])
    rim = np.array(loop)
    q = v[rim].copy()
    centre = np.array([0.0, -27.0, -99.0])
    for s in [0.82, 0.65, 0.49, 0.35, 0.21, 0.11]:
        inner = len(v) + np.arange(len(rim))
        v = np.vstack([v, centre + (q - centre) * s])
        t = np.vstack(
            [
                t,
                np.c_[np.roll(rim, -1), rim, inner],
                np.c_[np.roll(inner, -1), np.roll(rim, -1), inner],
            ]
        )
        rim = inner
    t = np.vstack([t, np.c_[np.roll(rim, -1), rim, np.full(len(rim), len(v))]])
    v = np.vstack([v, centre])
    x, y, z = v.T.copy()
    w = (
        ease((-z - 61.0) / 20.0)
        * ease((53.0 - abs(x)) / 23.0)
        * ease((35.0 - abs(y + 30.0)) / 17.0)
    )
    v[:, 2] += w * (-98.81 + 0.0131 * x * x + 0.0057 * (y + 24.0) ** 2 - z)
    gentle(t, v, w, 14, 0.63, 0.061)
    parts = []
    for side, ids, p, f, target in divide(v, t, len(v)):
        uv = planar(p, f, target, 0.0035)
        if np.any(orient(uv, f) <= 0.0):
            raise ValueError("healed face UV")
        rect = {0: (830, 194, 8, 1016), 1: (177, 8, 8, 1009), -1: (1016, 847, 8, 1009)}[side]
        parts.append((ids, f, fit(uv, *rect) / 1024.0))
    b = np.concatenate([j[0] for j in parts])
    f = np.vstack([p[1] + sum(len(k[0]) for k in parts[:i]) for i, p in enumerate(parts)])
    uv = np.vstack([j[2] for j in parts])
    return v[b], f, uv, np.zeros(len(b))


def head(d, role):
    if role == "mouthless":
        v, t, u, r = heal(d)
    else:
        v, t, u, r = d["v"], d["t"], d["u"], d["ring"]
    return field(v, role), t, u, flex(v, role), r


def hair(v):
    x, y, z = v.T
    descent = ease((-z - 36.0) / 36.0) * ease((110.0 - y) / 130.0)
    tail = ease((z - 106.0) / 14.0) * ease((40.0 - y) / 23.0)
    wisp = descent * ease((69.0 - abs(x)) / 34.0) * ease((-z - 72.0) / 24.0)
    return np.c_[
        1.093 * x + x * 0.067 * wisp,
        y - 13.31 * descent - 0.292 * (y + 20.0) * tail,
        z - 4.21 * descent - 0.328 * (z - 120.0) * tail,
    ]
