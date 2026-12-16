"""A compressed half smile, with the incisors offset under a lifted upper lip."""

import numpy as np
from hollow import enamel, grimace
from pupils.shape import bell, ease, gentle
from tutor import snarl


def seam(x):
    return (
        -31.68
        - 0.073 * x
        + 0.00094 * x * x
        + 1.07 * bell(x, -16.0, 7.88)
        + 0.66 * bell(x, 12.1, 6.72)
    )


def lips(v, t):
    q, f, n = snarl.carve(v, t)
    x, y, z = q[n:-1].T
    k = np.arange(len(x)) // snarl.STEPS
    roll = ease((k + 0.71) / 5.0) * ease((22.4 - k) / 6.64)
    width = x + 1.18 * roll
    h = y - snarl.seam(x)
    op = bell(k, 11.0, 3.84)
    spread = 1.0 + roll * (0.292 * op + 0.216 * bell(x, 15.0, 8.99) - 0.068 * bell(x, -11.74, 6.57))
    y += roll * (seam(width) - snarl.seam(x) + h * (spread - 1.0))
    x[:] = width * (1.0 + roll * (-0.006))
    z += roll * (1.54 + 0.021 * width + 1.34 * bell(width, 0.0, 14.81))
    z -= roll * 2.37 * bell(width, -17.0, 10.4)
    # Return the bottom of the cheek to the smiling side of the lip.
    x, y, z = q.T.copy()
    sel = (
        (np.arange(len(q)) < n + 120)
        * bell(abs(x), 29.0, 9.77)
        * bell(y, -27.0, 18.0)
        * ease((-z - 57.0) / 22.0)
    )
    q[:, 1] += sel * (3.8 - 0.077 * x)
    gentle(f, q, 0.44 * sel, 4)
    return q, f, n


def teeth(v, t):
    q, f = enamel.crowns()
    x, y, z = q.T
    h = y - grimace.center(x)
    z -= 0.0181 * x * x
    x *= 0.768
    y[:] = (
        seam(x)
        + 0.614 * h
        + 0.326 * np.maximum(-h, 0.0)
        - 3.69
        - 0.005 * x
        - 0.51 * bell(x, -12.0, 7.7)
    )
    z += 0.019 * x * x + 5.6 + 1.38 * ease((-h - 0.33) / 1.3) + 0.54 * np.cos(0.263 * x + 1.77)
    z += 4.1 * ease((abs(x) - 9.62) / 12.8)
    return enamel.seat(v, t, q, f)
