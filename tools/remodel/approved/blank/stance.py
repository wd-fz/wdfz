"""The shadow stands almost heel to heel, toes turned slightly out."""

import numpy as np
from meshutil import vertex_normals, weld
from pupils.shape import bell, ease
from wraith import chart, oxford, stride

SPACING = 87.0
SPLAY = 0.086


def relast(v):
    x, y, z = v.T
    shoe = abs(x) - 130.0 + 0.105 * z - 1.83 * bell(z, -93.0, 31.0)
    toe = ease((-z - 86.0) / 69.0)
    # Round the flattened cap and break the leather at the flex line.
    x += np.sign(x) * toe * (0.043 * shoe - 0.31)
    top = ease((y - 14.0) / 38.0)
    y += top * (
        2.3 * toe
        - 1.48 * bell(z, -117.0 - 0.16 * shoe, 4.1)
        + 0.84 * bell(z, -111.0 - 0.2 * shoe, 4.6)
    )
    z += top * toe * 3.5


def shoes(p):
    oxford.install(p, relast)
    v = p["POSITION"].astype(float) * 1000.0
    x, y, z = v.T
    side = np.sign(x)
    d = abs(x) - 130.0
    h = z - 7.0
    x[:] = side * (SPACING + d * np.cos(SPLAY) - h * np.sin(SPLAY))
    z[:] = 7.0 + d * np.sin(SPLAY) + h * np.cos(SPLAY)
    t = p["indices"].astype(int)
    q, f, b = weld(v, t, 0.0002)
    chart.install(p, v, t, p["TEXCOORD_0"].astype(float), vertex_normals(q, f)[b])


def pose(a):
    shoes(a.parts[3])
    # The shorter leg and longer unscaled stride need extra clearance
    # between keys, especially the sample after heel strike.
    offsets = [1.15, 1.12, 0.99, 1.04, 0.904, 1.19, 1.21, 1.06, 0.32]
    stride.fit(a, 3, 907.0, 1.0, offsets)
    stride.settle(a, 0.58, 0.71, 4.16)
