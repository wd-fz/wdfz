"""Worn broad toe, flatter tread and a compressed heel for the garage boots."""

import numpy as np
from pupils.shape import bell, ease
from wraith import oxford


def install(p):
    oxford.install(p, shape)
    v = p["POSITION"]
    v[:, 0] += np.sign(v[:, 0]) * (0.0223 + 0.007 * ease((-v[:, 2] - 0.018) / 0.165))


def shape(v):
    x, y, z = v.T
    sign = np.sign(x)
    depth = y.copy()
    ridge = ease((depth - 13.7) / 32.0)
    shoulder = ease((-z - 77.0) / 58.0)
    heel = ease((z + 52.0) / 66.0)
    arch = bell(z, -18.0, 37.0)
    width = np.abs(x) - (130.0 - 0.105 * z + 1.83 * bell(z, -93.0, 31.0))
    # Keep full contact on the tread, flatten the arch a few mm at
    # the heel and round the steel cap into the crease of the vamp.
    y -= 5.16 * arch * (1.0 - ease((depth - 17.0) / 18.0)) * ease(depth / 19.0)
    y -= 4.25 * heel * bell(depth, 35.0, 32.0) * ease(depth / 22.0)
    y += 3.46 * bell(depth, 16.0, 13.0) * shoulder * ease(depth / 15.0)
    y += ridge * (1.73 + 7.12 * shoulder) * (1.0 - heel)
    y -= 1.59 * ridge * bell(z, -129.0 + width * 0.08, 5.5)
    y += 1.11 * ridge * bell(z, -116.0 - width * 0.13, 6.3)
    x += sign * width * (0.04 + 0.058 * ridge) * shoulder
    x += sign * 1.68 * bell(z, -169.0, 38.0) * ridge
    z -= 3.24 * ridge * bell(z, -191.0, 14.0)
