"""Set the eyes back to the depth seen in the approved profile (cornea about 3 cm behind the nose tip)."""
import numpy as np


def push_eyes(head, eyes, amount=0.008):
    H = head.copy(); E = eyes.copy()
    for sgn in (1, -1):
        sel = np.sign(eyes[:, 0]) == sgn
        c = eyes[sel].mean(0)
        r = np.sqrt(((head[:, 0] - c[0]) / 0.030) ** 2 + ((head[:, 1] - c[1]) / 0.022) ** 2)
        w = np.clip(1 - r, 0, 1)
        w = w * w * (3 - 2 * w)
        w *= np.clip((-head[:, 2] - 0.085) / 0.02, 0, 1)
        H[:, 2] += amount * w
        E[sel, 2] += amount
    return H, E
