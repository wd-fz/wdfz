"""Restore the classmate's pinnae, cheeks, nostrils and asymmetric smile, in mm."""

import numpy as np
from meshutil import adjacency

from .shape import avg, bell, ease, gentle, repair


def rim(q, t):
    from scipy.sparse.csgraph import dijkstra

    E = np.sort(np.vstack([t[:, [0, 1]], t[:, [0, 2]], t[:, [1, 2]]]), 1)
    e, c = np.unique(E, axis=0, return_counts=True)
    j = np.unique(e[c == 1])
    j = j[q[j, 1] > 1460.0]
    assert len(j) == 46
    A = adjacency(t, len(q))
    dist = dijkstra(A, unweighted=True, indices=j, min_only=True)
    x, y, z = q.T.copy()
    # Tuck the lining under the cheeks.
    for layer, w, back in [(2, 0.21, -100.0), (1, 0.51, -93.0), (0, 1.0, -88.6)]:
        m = dist == layer
        q[m, 2] += w * (back - z[m])
        q[m, 0] -= w * 0.15 * (x[m] + 4.0)
        q[m, 1] -= w * (0.145 + 0.075 * np.tanh((y[m] - 1499.0) / 12.0)) * (y[m] - 1499.0)
    # Keep the edge continuous where the source counts differ.
    gentle(t, q, ease((3.0 - dist) / 2.0), 4, 0.42, 0.18)
    return dist


def facial(v, t, guide):
    _, y, z = v.T
    q = v.copy()
    u, h, d = guide.T
    # Return pinnae to opposite sides of the head using the template's natural depth.
    pin = (
        ease((abs(u) - 55.0) / 13.0)
        * ease((d + 69.0) / 13.0)
        * ease((h - 1490.0) / 34.0)
        * ease((1640.0 - h) / 19.0)
    )
    shift = q - guide
    A = avg(t, len(q))
    for i in range(77):
        shift += 0.69 * (A @ shift - shift)
    face = ease((-z - 63.0) / 18.0) * ease((y - 1444.0) / 29.0) * ease((1618.0 - y) / 31.0)
    q += np.maximum(pin, face)[:, None] * (guide + shift - q)
    target = guide.copy()
    target[:, 0] *= 0.86
    target[:, 1] += 3.8
    target[:, 2] -= 17.5
    # Pull the lobule into the cheek, round the edge, blend into upper neck.
    lobe = (
        ease((1555.0 - h) / 31.0)
        * ease((abs(u) - 58.0) / 18.0)
        * ease((h - 1518.0) / 10.0)
        * ease((d + 61.0) / 17.0)
    )
    target[:, 0] -= np.sign(u) * 4.48 * lobe
    target[:, 1] += lobe * (1.96 + 0.19 * (abs(u) - 78.0) + 0.024 * (d + 30) ** 2)
    target[:, 2] += lobe * -0.96
    q += pin[:, None] * (target - q)
    wt = (
        ease((abs(u) - 39.0) / 18.0)
        * ease((d + 78.0) / 27.0)
        * ease((h - 1474.0) / 31.0)
        * ease((1613.0 - h) / 23.0)
    )
    mild = 1.0 - ease((abs(u) - 67.0) / 7.0) * ease((h - 1526.0) / 13.0) * ease(
        (1586.0 - h) / 8.0
    ) * ease((-d + 4.0) / 10.0)
    gentle(t, q, wt * mild, 9, 0.53, 0.17)
    # Chin and cheek plane
    a, b, c = q.T.copy()
    lower = bell(a, -1.2, 26.0) * bell(b, 1471.0, 12.0) * ease((-c - 86.0) / 22.0)
    q[:, 1] -= lower * 5.0
    q[:, 2] += lower * 2.85
    gentle(
        t,
        q,
        (
            0.54 * bell(b, 1478.0, 16.0) * ease((abs(a + 2) - 10.0) / 26.0)
            + 0.86 * bell(b, 1468.0, 8.0)
        )
        * ease((-c - 16.0) / 31.0),
        4,
    )
    rings = rim(q, t)
    X, Y, Z = q.T.copy()
    front = ease((-Z - 98.0) / 17.0)
    snarl = ease((-X - 4.0) / 20.0) * ease((X + 48.0) / 19.0)
    mouth = (
        front
        * ease((Y - 1466.0) / 14.0)
        * ease((1528.0 - Y) / 16.0)
        * ease((44.0 - abs(X + 3.0)) / 16.0)
    )
    # Arc from the lip tubercle to the raised corner.
    high = ease((Y - 1486.0 + 0.34 * (X + 3.0)) / 12.0)
    lift = (3.6 + 0.25 * snarl) * (1.0 - high) + high * (2.42 - 3.76 * snarl)
    q[:, 1] += mouth * lift
    q[:, 0] += mouth * (
        -2.86 * bell(X, -27.0, 12.0) * bell(Y, 1504.0, 5.3)
        + 1.92 * bell(X, -29.0, 7.0) * (1.0 - bell(Y, 1504.0, 5.3))
    )
    q[:, 2] += mouth * 0.93 * high
    slope = bell(X, -25.0, 9.0) * bell(Y, 1504.0, 11.0) * front
    gentle(
        t,
        q,
        0.74 * slope + bell(Y, 1505.0, 8.0) * bell(X, -12.0, 12.0) * front * 0.24,
        4,
        0.51,
        0.23,
    )
    # Carry the raised lip into the cheek.
    base = bell(abs(X), 42.0, 19.0) * bell(Y, 1504.0, 33.0) * ease((-Z - 37.0) / 52.0)
    q[:, 0] += np.sign(X) * 2.26 * base
    q[:, 2] -= 1.27 * base
    q[:, 1] -= 0.84 * bell(X, -1.2, 25.0) * bell(Y, 1467.0, 12.0) * ease((-Z - 81.0) / 21.0)
    # Round the lifted corners, philtrum and upper lip.
    X, Y, Z = q.T.copy()
    corner = bell(X, -30.0, 7.8) * bell(Y, 1504.0, 10.0) * ease((-Z - 106.0) / 9.0)
    q[:, 0] += corner * (2.15 + 0.62 * bell(Y, 1497.0, 4.0) - 1.15 * bell(Y, 1505.0, 3.0))
    q[:, 1] += corner * 2.75 * np.tanh((1504.0 - Y) / 6.0)
    q[:, 1] += 0.94 * bell(X, -11.0, 12.0) * bell(Y, 1494.0, 9.0) * ease((-Z - 106.0) / 10.0)
    gentle(t, q, corner, 4, 0.35, 0.155)
    # Fill the lower masseter and ease the plane beneath the corner.
    cheek = bell(abs(X), 46.0, 15.0) * bell(Y, 1499.0, 26.0) * ease((-Z - 28.0) / 53.0)
    q[:, 0] += np.sign(X) * 2.2 * cheek
    q[:, 2] -= 2.1 * cheek
    nose = bell(abs(X), 12.0, 8.0) * bell(Y, 1527.0, 7.1) * ease((-Z - 115.0) / 14.0)
    gentle(t, q, nose, 6, 0.52, 0.16)
    q[:, 0] += np.sign(X) * nose * 1.4
    X, Y, Z = q.T.copy()
    u = X + 3.28
    tip = bell(u, -0.42, 6.0) * bell(Y, 1524.0, 5.3) * ease((-Z - 129.0) / 8.0)
    wing = bell(abs(u), 12.4, 5.2) * bell(Y, 1527.0, 6.1) * ease((-Z - 125.0) / 9.0)
    nostril = bell(abs(u), 7.9, 3.25) * bell(Y, 1522.34, 2.51) * bell(Z, -134.0, 5.0)
    q[:, 1] += nostril * 1.34 - tip * 1.61 + wing * (1.19 - u * 0.10)
    q[:, 2] += nostril * 2.67 - tip * 1.35 - wing * 1.58
    q[:, 0] += wing * np.sign(u) * 1.22
    gentle(t, q, (tip * 0.31 + 0.27 * nostril + wing * 0.61), 3, 0.43, 0.17)
    # The raised ala blends into the cheek before the nasolabial fold.
    X, Y, Z = q.T.copy()
    roll = bell(X, -17.8, 6.72) * bell(Y, 1531.8, 6.94) * ease((-Z - 123.0) / 9.0)
    q[:, 2] += roll * 4.25
    q[:, 1] -= roll * 0.87
    gentle(t, q, roll * 0.71, 4, 0.46, 0.12)
    outside = (
        ease((abs(X) - 36.0) / 18.0)
        * ease((Y - 1454.0) / 39.0)
        * ease((1550.0 - Y) / 26.0)
        * ease((-Z - 34.0) / 22.0)
    )
    gentle(t, q, 0.79 * outside, 5, 0.51, 0.185)
    X, Y, Z = q.T.copy()
    inner = q.copy()
    lower = bell(Y, 1490.0, 20.0) * ease((-Z - 49.0) / 38.0) * ease((abs(X) - 15.0) / 19.0)
    q[:, 0] += lower * (1.62 * np.sign(X) + 3.98)
    q[:, 2] -= lower * (0.8 + 2.5 * ease((X - 8.0) / 19.0))
    # Put the column of the neck behind the angle of the mandible.
    throat = ease((1510.0 - Y) / 39.0) * ease((Z + 108.0) / 30.0)
    q[:, 0] += throat * (3.4 - X * 0.094)
    q[:, 2] += throat * (1.4 - 0.081 * (Z + 37.0))
    q[:, 1] -= throat * 1.12 * ease((-Z - 20.0) / 28.0)
    blend = ease((abs(X) - 17.0) / 18.0) * bell(Y, 1491.0, 23.0) * ease((-Z - 21.0) / 27.0)
    gentle(t, q, blend, 4, 0.62, 0.22)
    gentle(t, q, throat * 0.54, 3, 0.4, 0.2)
    q = inner + ease((rings - 1.0) / 3.7)[:, None] * (q - inner)
    return repair(v, t, q, 0.227)


def realign(v, t):
    """Seat both rows of teeth and close the open rim behind them."""
    from scipy.sparse.csgraph import connected_components

    n, g = connected_components(adjacency(t, len(v)))
    assert np.array_equal(np.bincount(g), [216] + [98] * 13)
    out = v.copy()
    for i in range(1, n):
        m = g == i
        c = v[m].mean(0)
        a, b, d = (v[m] - c).T
        top = i in (1, 3, 5, 7, 10, 12)
        bias = 0.048 if top else 0.21
        length = 0.724 if i == 13 else 0.89
        width = 0.94 if i in [1, 2, 4, 7, 8, 9, 10] else 0.986
        x = (a - b * bias) * width + b * bias * length
        y = b * length + (3.42 if top else 5.77)
        z = d * 0.94 + (2.96 if top else 6.85) + 2.4 * ((c[0] + 13.0) / 25.0) ** 2
        if i in [11, 13]:
            y += 0.92 if i == 13 else 0.56
            z += 1.33
        if i == 2:
            x -= 0.61
            y -= 0.51
        if top:
            y -= 0.40 * np.maximum(0.0, b - 1.5)
            z += 0.21 * np.maximum(0.0, b - 1.5)
        if i in [1, 2, 3, 4, 5, 6]:
            x -= 0.21
        if i in [1, 3, 5, 7]:
            x += 0.44 if i == 1 else (0.162 if i == 3 else 0.25) if i in [3, 5] else -0.07
        if i in [2, 4, 6]:
            x += 0.46 if i == 2 else 0.31 if i == 4 else 0.27
        if i in [8, 9]:
            x += 0.15 if i == 8 else -0.085
        if i == 10:
            x -= 0.41
        out[m] = c + np.column_stack([x, y, z])
    m = g == 0
    s = np.arange(216) // 12 / 8.5 - 1.0
    u = (v[m, 1] - 1500.96 - 0.012 * (v[m, 0] + 9.0)) / 18.42
    x = -4.35 + s * 33.3 * (1.0 - 0.164 * u**2)
    y = 1499.7 + u * (30.4 - 4.5 * s**2) + 6.98 * s**4 * np.minimum(0.0, u) ** 2
    z = (
        -68.0
        - (22.7 + 1.25 * u) * (s**2 + u**2 * (1.0 - s**2))
        + 6.1 * s**4 * np.minimum(0.0, u) ** 2
    )
    x += np.maximum(s, 0.0) ** 2 * (1.2 - 0.58 * u) * np.maximum(0.0, 1.0 - 1.5 * u**2)
    y -= (1.88 * np.exp(-(((s + 0.07) / 0.22) ** 2)) + 0.45) * np.minimum(0.0, u) ** 4
    z -= 1.94 * np.exp(-(((s - 0.824) / 0.17) ** 2) - ((u + 0.82) / 0.34) ** 2)
    z -= 3.5 * np.exp(-(((s - 0.972) / 0.159) ** 2) - ((u + 0.595) / 0.31) ** 2)
    y += 1.65 * np.exp(-(((s + 0.56) / 0.38) ** 2) - ((u - 0.948) / 0.23) ** 2)
    z -= 1.1 * np.exp(-(((s + 0.38) / 0.35) ** 2) - ((u - 0.948) / 0.18) ** 2)
    z -= 2.75 * np.exp(-(((s - 0.79) / 0.12) ** 2) - ((u + 0.85) / 0.149) ** 2)
    z -= 1.52 * np.exp(-(((s + 0.77) / 0.219) ** 2) - ((u - 0.805) / 0.205) ** 2)
    z -= 4.45 * np.exp(-(((s + 0.927) / 0.215) ** 2) - ((u + 0.827) / 0.33) ** 2)
    z -= 1.3 * np.exp(-(((s - 0.255) / 0.203) ** 2) - ((u + 1.0) / 0.24) ** 2)
    out[m] = np.column_stack([x, y, z])
    return out


def tuck(v):
    """Lift the lower lip into the crooked smile, carrying the lining and incisors with it."""
    q = v.copy()
    x, y, z = v.T
    crease = 1494.8 + 9.4 * ease((14.0 - x) / 40.0)
    d = y - crease
    front = ease((-z - 69.0) / 27.0) * ease((38.0 - abs(x + 5.0)) / 12.0)
    roll = front * bell(d, 0.0, 11.4)
    corner = bell(x, -26.0, 6.3)
    q[:, 1] -= roll * ((0.165 + 0.17 * corner) * d + 0.71 * bell(x, -10.0, 12.0) - 0.35 * corner)
    q[:, 0] += roll * corner * (-0.31 + 0.026 * d**2)
    q[:, 2] -= roll * (0.93 * bell(d, -6.4, 3.9) + 0.57 * bell(d, 6.3, 4.2))
    return q
