"""Sewn panels and their labels in the shared 2048 x 1024 cloth chart."""

import numpy as np
from wraith import stitch

from . import notions, rent, tracksuit


def panels():
    items = list(tracksuit.panels()) + list(tracksuit.trousers())
    marks = []
    rims = []
    for k in (0, 1):
        items[k], d, edge = rent.cut(items[k], k == 1)
        marks.append(d)
        rims.append(edge)
    items.extend(notions.extras(items[0]))
    attr = []
    for k, (v, *_) in enumerate(items):
        item = marks[k] if k < 2 else np.zeros((len(v), 2))
        attr.append(np.c_[item, np.full(len(v), k)])
    return items, np.vstack(attr), rims


def join(p):
    items, data, rims = panels()
    sel = stitch.join(p, items)
    return data[sel], items, sel, rims
