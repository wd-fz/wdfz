"""Tailor the uniform, preserving the original eight skinned surfaces."""

import numpy as np

from . import coat, insignia, manus, revers, stitch, tear


def outfit(a):
    panels = list(stitch.pieces())
    pockets = list(tear.flaps(panels[0]))
    labels = []
    edges = []
    for i in (0, 1):
        panels[i], mask, ring = tear.cut(panels[i], i == 1)
        labels.append(mask)
        edges.append(ring)
    shirt = list(revers.shirt())
    parts = [
        *panels,
        *revers.lapels(coat.shell()[0]),
        insignia.card(),
        *pockets,
        *revers.backing(panels[0]),
    ]
    for v, *_ in parts[2:]:
        labels.append(np.zeros((len(v), 2)))
    marker = np.vstack([np.c_[m, np.full(len(m), j)] for j, m in enumerate(labels)])
    sel = stitch.join(a.parts[1], parts)
    stitch.join(a.parts[2], shirt)
    stitch.join(a.parts[3], insignia.braid())
    stitch.join(a.parts[4], insignia.links())
    stitch.join(a.parts[5], insignia.fasteners(panels[0], shirt[0]))
    hands = manus.install(a.parts[7])
    return dict(wool=marker[sel], hands=hands), panels, edges


def uniform(a, end=8, thread=0):
    v = []
    f = []
    n = []
    ids = []
    for k, p in enumerate(a.parts[:end]):
        if k == thread:
            continue
        f.append(p["indices"].astype(int) + sum(map(len, v)))
        v.append(p["POSITION"].astype(float) * 1000.0)
        n.append(p["NORMAL"].astype(float))
        ids.extend([k] * len(v[-1]))
    return dict(v=np.vstack(v), t=np.vstack(f), n=np.vstack(n), ids=np.array(ids))
