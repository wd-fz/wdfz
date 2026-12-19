"""Reopen the crumpled shirt front and fit both rows of cuff links."""

import numpy as np
from pupils.shape import avg, bell, ease, improve, unit
from scipy.interpolate import PchipInterpolator


def opening(x, y):
    axis = -1.8 - 6.9 * ease((1326.0 - y) / 143.0) - 1.21 * np.sin(0.027 * y)
    cut = 15.8 + np.maximum(0.0, y - 1173.0) * 0.137
    cut -= 9.2 * ease((y - 1383.0) / 67.0)
    return axis, cut


def flat(v, q, t, core):
    f = t[(core[t] > 0.83).all(1)]
    a, b, c = v[f].transpose(1, 0, 2)
    goal = np.maximum(0.62, 0.279 * np.linalg.norm(np.cross(b - a, c - a), axis=1))
    for _ in range(540):
        a, b, c = q[f, :2].transpose(1, 0, 2)
        cross = (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0]) - (b[:, 0] - a[:, 0]) * (
            c[:, 1] - a[:, 1]
        )
        low = cross < goal
        if not low.any():
            return
        j = f[low]
        d = q[j[:, [1, 2, 0]], :2] - q[j[:, [2, 0, 1]], :2]
        grad = np.stack([-d[:, :, 1], d[:, :, 0]], axis=-1)
        delta = ((1.14 * goal[low] - cross[low]) / np.maximum(1.0e-8, (grad**2).sum((1, 2))))[
            :, None, None
        ] * grad
        m = np.zeros_like(q[:, :2])
        np.add.at(m, j, delta)
        q[:, :2] += m / np.maximum(1, np.bincount(j.ravel(), minlength=len(v)))[:, None]
    raise ValueError("front folds", low.sum())


def press(v, t, collar_edge):
    from .topology import order

    x, y, z = v.T
    a = np.abs(x)
    A = avg(t, len(v))
    core = (
        ease((102.0 - a) / 44.0)
        * ease((y - 952.0) / 37.0)
        * ease((1373.0 - y) / 33.0)
        * ease((-z - 62.0) / 26.0)
    )
    q = v.copy()
    for _ in range(56):
        q[:, :2] += core[:, None] * (
            0.83 * ((A @ q)[:, :2] - q[:, :2]) + 0.019 * (v[:, :2] - q[:, :2])
        )
    flat(v, q, t, core)
    x, y, z = q.copy().T
    a = np.abs(x)
    axis, cut = opening(x, y)
    band = np.abs(x - axis)
    u = band - cut
    area = (
        ease((133.0 - a) / 58.0)
        * ease((y - 944.0) / 49.0)
        * ease((1401.0 - y) / 39.0)
        * ease((-z - 40.0) / 38.0)
    )
    # Shirt profile from belt to notch. Gentle roll on the padded jacket fronts.
    span = [935.0, 969.0, 1004.0, 1080.0, 1140.0, 1190.0, 1265.0, 1320.0, 1360.0, 1400.0, 1435.0]
    cross = [180.0, 177.0, 171.0, 165.0, 160.0, 155.0, 144.0, 127.0, 113.0, 93.0, 76.0]
    front = PchipInterpolator(span, cross)(np.clip(y, 935.0, 1435.0))
    convex = 0.00332 - 0.00215 * ease((y - 1154.0) / 153.0)
    crest = front - convex * a * a
    tumble = 1.3 * np.sin(y * 0.048 + x * 0.059) * ease((1196.0 - y) / 121.0)
    lapel = bell(u, 15.0, 36.0) * ease((y - 1106.0) / 105.0)
    placket = 0.98 * ease((13.6 - band) / 4.0) + 0.51 * bell(band, 11.0, 3.2)
    barrel = crest + tumble + placket
    extra = ease((u + 5.1) / 10.6)
    barrel += extra * (5.85 + 3.75 * lapel + 2.45 * bell(u, 3.4, 10.0))
    q[:, 2] += area * (-barrel - z)
    # Shape both points of the folded collar and their open underside.
    depth = ease(order(v, t, collar_edge) / 5.0)
    cutline = y - 1427.0 - 1.45 * np.sin(np.arctan2(x, -z - 15.0)) + 1.66 * (a - 28.5)
    collar = (
        ease((a - 14.0) / 16.0)
        * ease((64.0 - a) / 13.0)
        * ease((-z - 52.0) / 19.0)
        * ease((1433.0 - y) / 14.0)
    )
    q[:, 2] -= depth * collar * (4.95 * bell(cutline, 5.0, 11.1) - 1.26 * bell(cutline, -9.0, 10.7))
    rolled = band - 6.1 - 0.55 * (y - 1392.0)
    q[:, 2] -= (
        depth
        * 1.29
        * bell(rolled, 2.0, 5.3)
        * ease((y - 1383.0) / 9.0)
        * ease((1410.0 - y) / 9.0)
        * ease((-z - 66.0) / 12.0)
    )
    return improve(v, t, q, 0.185)


def buttons(v, t, original):
    x, y, z = v.T
    q = v.copy()
    A = avg(t, len(v))
    for side in [-1, 1]:
        left = side < 0
        centers = np.array(
            [[-239.85, 906.3, 21.56], [-237.34, 925.64, 22.03], [-234.26, 944.96, 22.7]]
            if left
            else [[235.19, 921.59, 22.14], [239.7, 948.95, 23.43], [242.2, 973.28, 25.21]]
        )
        n = unit(np.array([-0.413, 0.0, 0.91] if left else [0.703, 0.0, 0.71]))
        target = [908.0, 930.0, 952.0]
        h = PchipInterpolator(
            [880.0, 892.0, *centers[:, 1], 1045.0], [880.0, 892.0, *target, 1045.0]
        )
        group = (
            ease((side * x - 169.0) / 28.0) * ease((y - 881.0) / 29.0) * ease((1043.0 - y) / 38.0)
        )
        q[:, 1] += group * (h(np.clip(y, 880.0, 1045.0)) - y)
        dist = np.linalg.norm(original[:, None] - centers, axis=2)
        i = np.argmin(dist, axis=1)
        g = original - centers[i]
        D = g @ n
        planar = g - D[:, None] * n
        cap = centers[i].copy()
        cap[:, 1] = np.array(target)[i]
        cap[:, 0] += -1.77 if left else 0.0
        cap -= n * (0.58 if left else -2.07)
        scale = np.array([0.835, 0.85, 0.78] if left else [0.767, 0.774, 0.773])
        button = cap + planar * scale[i, None] + 0.71 * D[:, None] * n
        weight = ease((10.6 - np.min(dist, axis=1)) / 2.95)
        fixed = weight[:, None] * (button - q)
        for _ in range(32):
            delta = 0.832 * (A @ fixed)
            fixed = delta + weight[:, None] * (button - q - delta)
        q += fixed
    return improve(v, t, q, 0.271)
