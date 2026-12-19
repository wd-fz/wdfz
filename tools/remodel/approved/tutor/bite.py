"""Re-arc each row under the lifted side of the lip."""

import numpy as np
from hollow import enamel, grimace
from pupils.shape import ease

from .snarl import seam


def teeth(v, t):
    q, f = enamel.crowns()
    x, y, z = q.T
    angle = y - grimace.center(x)
    z -= 0.0181 * x * x
    x *= 0.781
    y[:] = seam(x) + 0.623 * angle + 0.325 * np.maximum(-angle - 0.29, 0.0) - 3.26 - 0.037 * x
    # Both lower canines sit behind their counterparts. Leave the
    # left incisor high and taper the dental arch at the corners.
    z += 0.0194 * x * x + 4.74 + 1.96 * ease((-angle - 0.34) / 1.38)
    z += 0.54 * np.sin(x * 0.293 + 0.64)
    return enamel.seat(v, t, q, f)
