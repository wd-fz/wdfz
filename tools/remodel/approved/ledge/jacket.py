"""Black warm-up jacket. A shallow open zip, ruched shoulders and wide cuffs."""

import numpy as np
from blank import collar, knit, shirt
from pupils.shape import bell, ease
from wraith import bind, stitch


def grade(v):
    x, y, z = v.T
    a = abs(x)
    front = ease((-z - 17.0) / 62.0)
    seam = ease((90.0 - a) / 51.0)
    zip = seam * front * bell(y, 1331.0, 145.0)
    y += 39.6 * zip
    y -= 31.8 * ease((1120.0 - y) / 143.0)
    y += ease((y - 1454.0) / 73.0) * 11.6 * ease((z + 57.0) / 42.0)
    z *= 1.0 - 0.052 * ease((1480.0 - y) / 137.0)
    x += np.sign(x) * ease((a - 96.0) / 60.0) * (4.87 + 2.1 * bell(y, 1210.0, 162.0))
    z += bell(y, 1312.0, 128.0) * ease((z - 31.0) / 73.0) * 3.73


def front(v):
    x, y, z = v.T
    a = abs(x)
    side = np.sign(x)
    zfront = ease((-z - 22.0) / 56.0)
    hem = ease((1050.0 - y) / 106.0)
    y -= hem * zfront * 42.5 * ease((36.0 - abs(x - 1.4)) / 35.3)
    y -= hem * bell(a, 95.0, 20.0) * 3.27
    x += side * hem * ease((a - 53.0) / 86.0) * 5.24
    z += z * 0.046 * hem
    # Slanted welts with the fabric drawing away to their outer sides.
    s = a + 0.14 * (y - 1114.0) - 125.24
    gate = ease((y - 995.0) / 42.0) * ease((1224.0 - y) / 51.0) * zfront
    relief = 5.62 * bell(s, -5.0, 7.47) - 2.87 * bell(s, 5.6, 5.9) + 1.68 * bell(s, -17.1, 4.69)
    v[:, 2] -= gate * relief
    ribs = bell(y, 1006.0, 41.0) * ease((y - 941.0) / 45.0)
    crease = np.cos(0.148 * x - 0.062 * y) + 0.73 * np.cos(0.224 * x + 0.084 * y + 0.26)
    z -= ease((a - 18.0) / 34.0) * zfront * ribs * crease * 4.81
    # Fabric feeds into the elastic in unequal pleats. The crumpled
    # edge at the back sits lower on one side of the split.
    back = ease((z - 26.0) / 61.0) * ease((1295.0 - y) / 128.0) * ease((151.0 - a) / 34.0)
    back *= 1.0 - ease((-54.0 - x) / 24.0) * ease((1041.0 - y) / 25.0)
    pleat = np.cos(0.192 * x + 0.033 * y) + 0.56 * np.cos(0.133 * x - 0.057 * y)
    z += back * (5.26 * bell(y, 1013.0, 64.0) + 2.4 * bell(y, 1201.0, 146.0)) * pleat
    g = bell(y, 1228.0, 97.0) * np.cos(0.043 * y + 0.013 * a + 0.27 * side)
    z += back * 5.67 * g


def sleeve(v, side):
    q = v.reshape(-1, 37, 3)
    i = np.arange(len(q))[:, None]
    x, y, z = q.transpose(2, 0, 1)
    a = np.linspace(0.0, np.pi * 2.0, 37)[None, :]
    turn = ease((i - 8.0) / 13.0)
    cuff = ease((i - 18.0) / 7.0)
    y += turn * 31.8 + cuff * (1.61 + 15.11 * side)
    x += side * turn * (8.64 + 4.91 * cuff)
    z -= cuff * 1.3
    x += side * bell(i, 23.4, 1.96) * 7.34
    # Bunch the shell above the turned ribbing and at the elbow.
    d = bell(i, 21.0, 2.3)
    s = np.cos(5.0 * a - 0.37 * i + side) + 0.74 * np.cos(7.0 * a + 0.74 * i)
    pinch = 3.34 * s + 2.36 * np.sin(y * 0.17 + 2.24 * np.cos(a))
    loft = bell(i, 22.85, 1.41) * 4.71 + d * pinch
    loft += bell(i, 14.6, 3.68) * (1.01 + 1.96 * s)
    x += side * loft * np.cos(a)
    z += loft * np.sin(a)
    y += d * 3.74 * np.cos(2.93 * a + 0.67 * i)
    # Bend creases in the nylon travel from the armpit towards
    # the outside of the forearm. Preserve the exact shoulder ring.
    turn = bell(i, 14.6, 5.73) + 0.56 * bell(i, 21.7, 1.86)
    ridge = turn * (
        3.98 * np.cos(1.53 * i + 2.21 * np.sin(a) + 0.35 * side)
        + 2.71 * np.cos(1.89 * i + 1.43 * np.sin(2.0 * a) - 0.66 * side)
    )
    ridge *= ease(i / 6.0) * ease((26.0 - i) / 3.0)
    depth = (
        1.0 - ease((4.6 - abs(i - 15.0)) / 2.31) * ease((np.cos(a) - 0.23) / 0.41)
        if side < 0
        else 1.0
    )
    ridge *= depth
    x += side * np.cos(a) * ridge
    z += np.sin(a) * ridge
    y -= 0.83 * ridge
    q[:, -1] = q[:, 0]


def panels():
    items = list(knit.body())
    items.append(shirt.front(items[0]))
    items.append(collar.stand(items[0], items[3]))
    for k, (v, t, u, j, w) in enumerate(items):
        grade(v)
        if k == 4:
            x, y, z = v.T
            inner = (
                ease((y - 1459.0) / 31.0) * ease((78.0 - abs(x)) / 56.0) * ease((-z - 38.0) / 24.0)
            )
            inner *= np.repeat([0.0, -0.29, 0.56, 0.83, 0.83, 0.83, 0.83, 0.83], 93)
            y -= inner * 16.31
            z -= inner * 14.64 + np.repeat([0.0, 20.0, 5.0, 3.0, 3.0, 3.0, 3.0, 3.0], 93) * ease(
                (69.0 - abs(x)) / 49.0
            ) * ease((-z - 47.0) / 28.0)
        if k == 0:
            front(v)
        neckline(k, v)
        if k in (1, 2):
            side = 1 if k == 1 else -1
            sleeve(v, side)
            j, w = bind.arm(v.reshape(-1, 37, 3), side)
            j[:37], w[:37] = bind.trunk(v[:37])
        else:
            j, w = bind.trunk(v)
        yield v, t, u, j, w


def open_seams(items):
    from echo.rent import cut

    # Turn the UV seam to the inside of both arms. The split on the
    # left elbow continues across the twin stripes, including their join.
    ring = (np.arange(37) + 18) % 36
    ids = (37 * np.arange(30)[:, None] + ring).ravel()
    for k in (1, 2):
        v, f, u, j, w = items[k]
        items[k] = v[ids], f, u, j[ids], w[ids]
    items[0], back, hem = cut(items[0], False, (69, 30, 40, 47, 8.14, -16.7))
    items[2], arm, hole = cut(items[2], True, (37, 15, 13, 21, 7.61, 6.21), reverse=True)
    # Re-sample the bend on the new edge. A single inherited weight
    # would pull the raised lip through the cloth as the elbow folds.
    x, y, z = items[0][0].T
    slope = ease((z - 21.0) / 34.0) * ease((-x - 41.0) / 38.0) * ease((1124.0 - y) / 91.0)
    y -= slope * (x + 110.0) * 0.32 * bell(y, 982.0, 87.0)
    sleeve = items[2][0][1110:]
    sleeve[:, 1] -= 1.17 * bell(sleeve[:, 2], -7.1, 10.61)
    weights = items[2][4][1110:]
    weights[:, 2] = ease((1248.0 - sleeve[:, 1]) / 163.0)
    weights[:, 1] = 1.0 - weights[:, 2]
    return (back, arm), (hem, hole)


def neckline(k, v):
    # The grey undershirt droops in a shallow U between the two sides
    # of the zipper. Match its top thirteen vertices to the short rib.
    fall = 42.3
    across = np.linspace(-1.0, 1.0, 13)
    line = (1.0 - across**2) ** 1.04
    if k == 3:
        strip = v[:130].reshape(-1, 13, 3)
        blend = np.arange(10)[:, None] / 10.0
        strip[:, :, 1] -= fall * line * (1.0 - blend)
        strip[:, :, 2] += line * (1.0 - blend) * 9.8
    if k == 4:
        collar = v.reshape(-1, 93, 3)
        phase = np.arange(93)
        at = np.minimum(phase, 92 - phase)
        base = np.r_[line[6:], np.zeros(79), line[:7]]
        end = ease((21.0 - at) / 19.0) ** 1.36
        alpha = np.array([0.0, 0.95, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0])[:, None]
        drop = base + (end - base) * alpha
        collar[:, :, 1] -= fall * drop
        collar[:, :, 2] += drop * 9.8
        mix = ease((24.0 - at) / 12.0)
        collar[1, :, 1] += mix * (collar[2, :, 1] - 6.1 - collar[1, :, 1])
        collar[1, :, 2] += mix * (collar[2, :, 2] - 0.81 - collar[1, :, 2])
        collar[2:, :, 1] += mix * 5.47
        collar[1:, :, 2] += mix * 5.13
        collar[1:, :, 0] *= 1.0 + 0.099 * ease((at - 3.0) / 13.0)
        collar[1:, :, 2] -= 6.6 * mix
        collar[1:, :, 1] -= ease((at - 19.0) / 15.0) * 7.6


def fit(p):
    from . import stance, zipper

    items = list(panels()) + list(stance.pants())
    marks, rims = open_seams(items)
    items.extend(zipper.extras(items[0]))
    items.extend(zipper.pocket(items[0], s) for s in (1, -1))
    labels = []
    for k, (v, *_) in enumerate(items):
        d = marks[k // 2] if k in (0, 2) else np.zeros((len(v), 2))
        labels.append(np.c_[d, np.full(len(v), k)])
    from .shoulder import raise_sleeves

    raise_sleeves(items)
    index = stitch.join(p, items)
    return np.vstack(labels)[index], items, index, rims
