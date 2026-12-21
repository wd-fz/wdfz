"""Carry the clenched wrists just in front of the coat's side seams."""

import numpy as np
from meshutil import vertex_normals, weld
from pupils.shape import bell, ease
from wraith import chart


def relax(v):
    x, y, z = v.T
    f = ease((1266.0 - y) / 317.0)
    z -= f * (33.8 + 4.16 * np.sign(x))
    x[:] -= np.sign(x) * (3.16 * bell(y, 1134.0, 128.0) * ease((1263.0 - y) / 96.0) - 2.8 * f)


def lower(p, panels, studs):
    for k in [1, 2, 13, 14, 17, 18]:
        relax(panels[k][0])
    for k in [4, 6]:
        relax(studs[k][0])
    v = p["POSITION"].astype(float) * 1000.0
    relax(v)
    t = p["indices"].astype(int)
    q, f, b = weld(v, t, 0.0002)
    chart.install(p, v, t, p["TEXCOORD_0"].astype(float), vertex_normals(q, f)[b])
