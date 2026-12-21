"""Split shoulder tape, stand collar and a short diagonal rip above one elbow."""

import numpy as np
from echo import notions, rent, tracksuit
from pupils.shape import bell, ease
from wraith import stitch


def inside_seam(item):
    v, t, uv, j, w = item
    v = v.copy()
    x, y, z = v.T
    y += bell(y, 1269.0, 68.0) * ease((-x - 162.0) / 49.0) * (0.716 * z - 11.7)
    grid = np.arange(len(v)).reshape(-1, 37)
    i = np.roll(grid[:, :36], -9, axis=1)
    take = np.c_[i, i[:, 0]].ravel()
    return v[take], t, uv, j[take], w[take]


def fold(item):
    q, t, u, j, w = item
    x, y, z = q.T
    # Share the crease between upper arm and forearm. Widen the
    # blend zone over the inside so it can fold beyond ninety degrees.
    bend = np.clip((y - 1085.0) / 232.0 + 0.5, 0.0, 1.0)
    blend = 0.76 * bend + 0.24 * ease(bend)
    m = j[:, 2] == 7
    w[m, 1] = blend[m] * (1.0 - w[m, 0])
    w[m, 2] = (1.0 - blend[m]) * (1.0 - w[m, 0])
    z[m] += 5.0 * bell(y[m], 1092.0, 93.0) * ease((-z[m] - 5.0) / 43.0)


def panels():
    items = list(tracksuit.panels()) + list(tracksuit.trousers())
    fold(items[1])
    items.extend(notions.extras(items[0]))
    items[2], marks, rims = rent.cut(inside_seam(items[2]), True, (37, 9, 22, 32, 4.6, -16.0), True)
    attr = []
    for k, (v, *_) in enumerate(items):
        layer = marks if k == 2 else np.zeros((len(v), 2))
        attr.append(np.c_[layer, np.full(len(v), k)])
    return items, np.vstack(attr), rims


def fit(p):
    items, data, rims = panels()
    sel = stitch.join(p, items)
    return data[sel], items, sel, rims
