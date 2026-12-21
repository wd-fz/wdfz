"""Shape the sleeves around the actual schoolgirl elbow and wrist pivots."""

import numpy as np
from finish_mesh import unit
from loop import loop_subdivide
from meshutil import vertex_normals
from portrait.sportswear import surface

from .parts import piece
from .shape import improve


def map_jacket(t, s, i0, i1):
    def forward(t):
        return {
            (a, b): c for u, v, w in t.tolist() for a, b, c in ((u, v, w), (v, w, u), (w, u, v))
        }

    qa = forward(t)
    qb = forward(s)
    p = next(z for x, z in qa if x == i0)
    choices = []
    for r in [z for x, z in qb if x == i1]:
        lut = {i0: i1, p: r}
        todo = [(i0, p), (p, i0)]
        seen = set()
        ok = True
        while todo:
            i, g = todo.pop()
            if (i, g) in seen:
                continue
            seen.add((i, g))
            c = qa.get((i, g))
            d = qb.get((lut[i], lut[g]))
            if c is None and d is None:
                continue
            if c is None or d is None or lut.get(c, d) != d:
                ok = False
                break
            lut[c] = d
            todo.extend([(i, c), (c, g)])
        if ok and len(lut) == len(set(lut.values())) == 4910:
            choices.append(np.array([lut[k] for k in range(len(lut))]))
    if len(choices) != 1:
        raise ValueError(("not unique", len(choices)))
    return choices[0]


def sleeve(v, t, w, B, role, *, guide):
    from finish_mesh import bell, ease
    from meshutil import adjacency
    from portrait import cuffs
    from portrait.sportswear import prune
    from scipy.sparse.csgraph import connected_components

    # The two signed right-elbow anchors uniquely determine the oriented
    # correspondence. The historical garment has 1,250 construction points.
    _, a, b, _, _ = piece(guide, "male_casualsuit02", 1250)
    cage, f, _ = loop_subdivide(a, b, ())
    c = cage[map_jacket(t, f, 392, 38)]
    A = adjacency(t, len(v))
    D = A.sum(1).A1
    x, y, z = v.T
    u, h, d = c.T
    low = y < 1228.0
    n, g = connected_components(A[low][:, low])
    idx = np.flatnonzero(low)
    pieces = sorted([idx[g == i] for i in range(n) if sum(g == i) > 100], key=lambda q: x[q].mean())
    arm, body, other = pieces
    m = np.zeros(len(y))
    m[arm] = m[other] = 1.0
    for _ in range(17):
        m[~low] = (A @ m / D)[~low]
    # The two sleeve shafts connect to the jacket at the shoulders.
    q = v.copy()
    upper = ease((y - 1038.0) / 116.0)
    bicep = ease((y - 1128.0) / 145.0)
    wrist = ease((931.0 - y) / 58.0)
    fade = ease((1396.0 - y) / 105.0)
    sign = np.sign(u)
    # Maximal volume at the elbow. Narrow inside the armpit.
    axis = 181.0 - 6.0 * ease((y - 900.0) / 105.0) - 12.0 * ease((y - 1028.0) / 208.0)
    mid = 213.0 - 16.0 * wrist - 10.0 * bicep
    extent = 0.774 + 0.155 * wrist + 0.035 * upper - 0.13 * ease((y - 1169.0) / 110.0)
    arm_x = mid + (abs(u) - axis) * extent
    arm_z = 0.975 * d - 67.0 + 32.2 * ease((y - 881.0) / 264.0) + 10.0 * bicep - 10.0 * wrist
    ax = 0.83 * arm_x + 0.17 * abs(x)
    az = 0.87 * arm_z + 0.13 * z
    rim = ease((y - 855.0) / 102.0)
    mix = ease((abs(u) - 53.0) / 62.0)
    limit = 0.961 - 0.126 * ease((1107.0 - y) / 212.0)
    trunk_x = abs(x) + (abs(u) * limit - abs(x)) * mix
    trunk_z = z + (d - 28.0 - z) * mix * ease((y - 954.0) / 161.0) * 0.844
    amount = fade * ease((abs(x) - 44.0) / 63.0)
    trunk_x += 9.8 * ease((955.0 - y) / 101.0) * ease((z + 43.0) / 73.0)
    trunk_z += 5.8 * ease((955.0 - y) / 101.0) * ease((z - 12.0) / 45.0)
    trunk_x += 4.3 * ease((948.0 - y) / 77.0) * bell(z, -39.0, 63.0) * ease((x - 44.0) / 55.0)
    az += 24.0 * bell(y, 1070.0, 118.0) * ease((-az + 20.0) / 90.0)
    ax += 9.6 * ease((y - 1101.0) / 108.0) * ease((1359.0 - y) / 82.0)
    arch = bell(y, 1160.0, 99.0)
    ax -= arch * (6.1 + 19.0 * ease((205.0 - abs(u)) / 74.0))
    ax -= 9.0 * bell(y, 914.0, 54.0) * ease((201.0 - abs(u)) / 45.0)
    az -= 5.5 * bell(y, 888.0, 54.0) * ease((z + 71.0) / 33.0)
    trunk_x += arch * 7.6 * ease((abs(u) - 63.0) / 60.0)
    trunk_x -= (
        8.0 * ease((y - 1109.0) / 109.0) * ease((1344.0 - y) / 83.0) * ease((abs(x) - 73.0) / 48.0)
    )
    q[:, 0] += amount * (sign * (m * ax + (1.0 - m) * trunk_x) - x)
    q[:, 2] += amount * (m * az + (1.0 - m) * trunk_z - z)
    q[:, 1] += amount * m * (0.38 * (h - y) - 1.06 * rim + 16.0 * wrist)
    # Diffuse the fold through the shoulder and iron the inside of each elbow.
    smooth = ease((y - 1120.0) / 115.0) * ease((1405.0 - y) / 106.0) * ease((abs(x) - 73.0) / 56.0)
    for _ in range(36):
        q += 0.52 * smooth[:, None] * (A @ q / D[:, None] - q)
    soft = bell(y, 1161.0, 66.0) * ease((-x - 127.0) / 47.0) * ease((z + 13.0) / 41.0)
    for _ in range(21):
        q += 0.52 * soft[:, None] * (A @ q / D[:, None] - q)
    for ix, k in [(arm, 15), (other, 6)]:
        wrist = y - B[k + 2, 1, 3] * 1000
        elbow = y - B[k + 1, 1, 3] * 1000
        reach = ix[elbow[ix] < 137.0]
        a = cuffs.cuff(wrist + 7.6 * ease((65.0 - wrist) / 69.0))[reach]
        b = cuffs.join(elbow[reach] * 0.733)
        w[reach] = 0.0
        w[reach, k + 2] = a
        w[reach, k + 1] = b * (1.0 - a)
        w[reach, k] = (1.0 - b) * (1.0 - a)
    f = ease((y - 1100.0) / 102.0) * ease((1407.0 - y) / 69.0) * ease((abs(x) - 79.0) / 27.0)
    for _ in range(45):
        w += 0.74 * f[:, None] * (A @ w / D[:, None] - w)
    keep = 0.95 * ease((1034.0 - y[body]) / 62.0)
    for k in [10, 19]:
        w[body, 0] += w[body, k] * keep
        w[body, k] *= 1.0 - keep
    w[:] = prune(np.maximum(w, 0.0))
    return improve(v, t, q, 0.241)


def hemline(actor):
    """Clear the heels and support the seated pose on both thighs."""
    from finish_mesh import ease

    for cnt in [3485, 144]:
        p, v, t, r, b = piece(actor, "R05_casualsuit", cnt)
        q = v.copy()
        x, y, z = v.T
        if cnt == 3485:
            where = ease((294.0 - y) / 107.0) * ease((z + 28.0) / 65.0)
            bias = 9.0 + 20.0 * ease((12.0 - x) / 73.0)
            q[:, 2] -= (
                bias
                * ease((z + 19.0) / 70.0)
                * ease((y - 523.0) / 122.0)
                * ease((815.0 - y) / 126.0)
            )
            corner = ease((105.0 - abs(x)) / 46.0)
            q[:, 2] += where * (17.0 + 3.0 * (x < 0.0)) * corner
            q[:, 0] -= where * 4.2 * np.sign(x) * corner * ease((166.0 - y) / 31.0)
            q[:, 2] += where * (17.0 + 2.0 * np.sign(x))
            q[:, 0] += where * (x - np.sign(x) * 87.0) * 0.082 * ease((165.0 - y) / 28.0)
        else:
            q[:, 2] -= 7.0 * ease((z + 1.0) / 42.0)
        p["POSITION"][r] = q[b] * 0.001
        surface(p, r, vertex_normals(q, t)[b], np.ones(len(b)))


def cords(actor, fold):
    from portrait.xu_action import bind

    from pupils.zipper import tube

    rim = fold[1, -1]
    turn = fold[1, -2]
    facing = -unit(np.cross(np.gradient(0.6 * rim + 0.4 * turn, axis=0), rim - turn))
    tangent = unit(rim - turn)
    tape = actor.by_name("R05_Piping")
    center = 0.58 * rim + 0.42 * fold[0, -1] + tangent * 0.64
    thread = 0.61 * rim + 0.39 * turn + facing * 0.31
    weights = np.zeros((72, 23))
    weights[:, 2] = 0.59
    weights[:, 3] = 0.41
    for j, (path, radius) in enumerate([(center, 1.53), (thread, 0.58)]):
        ix = slice(j * 432, (j + 1) * 432)
        tape["POSITION"][ix] = tube(path, 6, radius, facing) * 0.001
        bind(tape, ix, np.arange(432) // 6, weights)
    n = vertex_normals(tape["POSITION"].astype(float) * 1000.0, tape["indices"])
    surface(tape, slice(0, 864), n[:864], np.ones(864))
