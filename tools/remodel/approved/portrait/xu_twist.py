"""R04. Blend the jaw into the neck and allow the bob to slide above the headset."""

import numpy as np
from finish_mesh import ease


def neck(v):
    x, y, z = v.T
    a = np.abs(x + 2.4)
    front = np.maximum(-z - 4.0, 0.0)
    # Facial expression is rigid, hair below the helix follows the neckline.
    R = (
        y
        - 1459.0
        + 1.02 * np.hypot(front, 0.53 * a)
        - 0.12 * a
        + 0.151 * front
        - ease((z + 19.0) / 96.0) * (8.0 + 0.31 * a)
    ) / 125.0
    r = np.clip(R, 0.0, 1.0)
    h = 0.085
    w = np.where(
        r < h, 0.5 * r * r / h, np.where(r > 1.0 - h, 1.0 - h - 0.5 * (1.0 - r) ** 2 / h, r - 0.5 * h)
    ) / (1.0 - h)
    return w


def setweights(p, r, w):
    select = w < 1.0 - 1.0e-5
    index = np.flatnonzero(r)[select]
    p["JOINTS_0"][index] = [4, 2, 0, 0]
    p["WEIGHTS_0"][index] = np.column_stack((w[select], 1.0 - w[select], np.zeros((len(index), 2))))


def bind(a):
    from .xu_mesh import pieces

    for name, p, r, b, v, t, w in pieces(a):
        if name == "head":
            s = neck(v)
            f = ease((v[:, 1] - 1422.0) / 7.0) * ease((1610.0 - v[:, 1]) / 6.0)
            use = (f > 1.0e-5) & ((s < 1.0 - 1.0e-5) | (w[:, 4] < 1.0 - 1.0e-5))
            index = np.flatnonzero(r)[use[b]]
            value = (w[:, 4] + (s - w[:, 4]) * f)[b][use[b]]
            p["JOINTS_0"][index] = [4, 3, 0, 0]
            p["WEIGHTS_0"][index] = np.column_stack((value, 1.0 - value, np.zeros((len(index), 2))))
        if name in ("bob", "sweepR", "sweepL"):
            setweights(p, r, (edge(v, t) if name == "bob" else neck(v))[b])
    p = a.by_name("R04_Locks")
    v = p["POSITION"].astype(float) * 1e3
    setweights(p, np.arange(len(v)) < 6384, fibers(v[:6384]))


def edge(v, t):
    r, c = np.mgrid[:70, :109]
    rho = np.zeros((len(v), 2))
    from .xu_mesh import chart as grid

    ij = grid(t, 108)
    rho[t] = np.c_[r.ravel(), c.ravel()][ij]
    r, c = rho.T

    def peak(a, b, s):
        return np.exp(-0.5 * ((a - b) / s) ** 2)

    w = neck(v)
    band = peak(r, 68.0, 1.2)
    w += (0.341 - w) * (0.42 * peak(c, 95.0, 3.0) * band)
    w -= (r == 69) * (0.034 * peak(c, 86.0, 2.7))
    w += 0.031 * peak(c, 58.0, 3.5) * peak(r, 68.0, 0.92)
    return w


def fibers(v):
    # Keep the low ends with the nape. Ease the section just behind the
    # ear into an oblique plane so a turn cannot shear two wisps together.
    _, y, z = v.T
    base = neck(v)
    plane = np.clip((y - 1450.0 - 0.38 * z) / 120.0, 0.0, 1.0)
    return base + 0.29 * ease((y - 1476.0) / 32.0) * (plane - base)
