"""Wrist, separate nails and finger pads fitted against the coping stone."""

import numpy as np
from blank import fingers
from meshutil import vertex_normals, weld
from pupils.shape import bell, ease
from wraith import chart


def hands(p):
    fields = fingers.fit(p)
    v = p["POSITION"].astype(float) * 1000.0
    t = p["indices"].astype(int)
    x, y, z = v.T
    side = np.sign(x)
    x += side * 17.4
    # The fingers already wrap around the front knuckles. Close each
    # fingertip individually; the little fingers sit lower on the slab.
    _, u, k = np.tile(fields, (2, 1)).T
    finger = np.maximum(0, k.astype(int))
    roll = np.where(
        side > 0.0,
        np.array([4.49, 3.39, 2.11, 8.51, 3.47])[finger],
        np.array([2.87, 1.15, -0.96, 3.79, 2.13])[finger],
    )
    pad = ease((u - 0.27) / 0.696)
    thumb = ease(u / 0.42) * bell(u, 0.61, 0.32)
    x -= side * np.where(k < 0.0, 0.0, roll * np.where(k == 4.0, thumb, pad))
    z += side * bell(y, 786.0, 22.0) * ease((-x * side + 220.0) / 38.0) * 0.59
    # Start the flex below the cuff. Bring the whole palm through the
    # turn before the proximal thumb folds in towards its own nail.
    w = p["WEIGHTS_0"]
    w[:, 0] = ease((y - 866.0) / 49.0)
    w[:, 1] = 1.0 - w[:, 0] - w[:, 2]
    q, f, b = weld(v, t, 0.0002)
    chart.install(p, v, t, p["TEXCOORD_0"].astype(float), vertex_normals(q, f)[b])
    return fields
