"""R05 male. Balance the lifted cheek and jaw, open the concha and part the fringe."""

import numpy as np

from .shape import bell, delivered, ease, gentle, improve, repair


def face(v, t):
    base = repair(v, t, balance(v, t))
    ear = pinna(base, t)
    return delivered(improve(v, t, ear, 0.248))


def balance(v, t):
    q = v.copy()
    x, y, z = v.T
    gate = ease((-z - 86.0) / 37.0)
    near = ease((y - 1452.0) / 23.0) * ease((1568.0 - y) / 19.0) * gate
    center = x + 2.0
    H = y - 1510.5 + 0.197 * center
    front = bell(center, 0.0, 32.0)
    # Keep the asymmetric raised cheek. Align the lower lip with the incisors.
    chin = bell(y, 1484.0, 24.0) * bell(center, 0.0, 37.0)
    mouth = bell(H, 3.0, 11.8) * bell(center, 0.0, 21.0)
    lower = bell(H, -13.0, 8.8) * bell(center, 0.0, 21.0)
    bridge = bell(center, 0.0, 12.0) * bell(y, 1532.0, 8.5)
    q[:, 2] += near * (6.1 * mouth - 0.71 * chin - 3.1 * lower + 1.9 * bridge)
    q[:, 2] -= 5.8 * chin * ease((-z - 70.0) / 50.0)
    q[:, 1] -= 0.78 * near * mouth
    q[:, 2] -= 3.3 * near * bell(y, 1526.0, 5.3) * front
    q[:, 0] += -1.05 * bell(y, 1543.0, 11.0) * bell(center, 0.0, 14.0) * near
    jowl = bell(y, 1492.0, 23.0) * bell(abs(center), 40.0, 18.0)
    q[:, 0] += 2.6 * np.sign(center) * jowl * ease((-z - 23.0) / 44.0)
    q[:, 2] -= 1.4 * jowl
    q[:, 2] += 1.5 * near * bell(y, 1532.0, 7.0) * bell(center, 0.0, 10.0)
    rim = bell(y, 1481.0, 15.0) * bell(z, -101.0, 42.0)
    wing = bell(y, 1532.0, 8.0) * bell(center, 0.0, 21.0) * ease((-z - 122.0) / 20.0)
    cheek = bell(y, 1537.0, 33.0) * bell(abs(center), 40.0, 15.0) * gate
    nose = near * bell(center, 0.0, 13.0) * bell(y, 1543.0, 17.0)
    philtrum = bell(center, 0.0, 10.0) * bell(H, 12.0, 8.0) * gate
    gentle(
        t,
        q,
        np.maximum.reduce(
            [0.65 * rim, 0.77 * wing, 0.56 * cheek, 0.32 * nose, 0.65 * philtrum, 0.44 * mouth]
        ),
        9,
    )
    # Round away the faceted jaw while preserving the hinge.
    gentle(t, q, np.maximum(0.72 * jowl, 0.61 * rim), 5)
    # Round the underside of the nasal tip while retaining a visible philtrum.
    u, h, d = q.copy().T
    alar = ease((-d - 147.0) / 13.0) * bell(u, -1.5, 16.0) * bell(h, 1535.0, 14.0)
    q[:, 1] += 4.5 * alar
    q[:, 2] += 3.5 * alar * ease((1539.0 - h) / 8.0)
    q[:, 2] -= 0.9 * bell(u, -2.0, 8.0) * bell(h, 1540.0, 6.0) * ease((-d - 152.0) / 12.0)
    q[:, 0] += 1.50 * alar * np.tanh((u + 1.2) * 0.28)
    bridge = bell(u, -1.0, 7.5) * bell(h, 1563.0, 13.0) * ease((-d - 143.0) / 12.0)
    q[:, 2] += 1.42 * bridge
    # Retract the sharp overhang at the edge of the open side of the mouth.
    q[:, 2] -= 2.98 * lower * gate
    q[:, 2] += 1.4 * mouth * ease((1516.0 - y) / 8.0) * gate
    q[:, 2] -= 1.55 * bell(y, 1479.0, 12.0) * bell(center, 0.0, 24.0) * gate
    q[:, 2] -= 2.34 * bell(y, 1512.0, 13.0) * bell(center, -19.0, 14.0) * gate
    fw = bell(y, 1515.0, 32.0) * bell(abs(center), 47.0, 20.0) * ease((-z - 35.0) / 39.0)
    q[:, 0] += np.tanh(0.11 * center) * fw * 1.95
    q[:, 2] -= 3.35 * fw
    gentle(t, q, np.maximum.reduce([0.45 * alar, 0.27 * front * near, 0.20 * fw]), 5, 0.51, 0.17)
    return q


def pinna(v, t):
    q = v.copy()
    x, y, z = v.T
    s = np.sign(x)
    a = abs(x)
    U = z + 51.1 - 2.6 * s
    V = y - 1582.3 + 1.06 * s
    region = (
        ease((32.0 - abs(U)) / 10.0)
        * ease((U + 24.0) / 10.0)
        * ease((37.0 - abs(V)) / 11.0)
        * ease((a - 43.0) / 11.0)
    )
    # Stretch the pinna vertically. Round off the lower margin in profile.
    d = U - 0.31 * V
    bowl = bell(d, -1.0, 8.5) * bell(V, 0.0, 7.4)
    tragus = bell(U, -10.2, 5.3) * bell(V, -2.1, 5.7)
    rim = bell(d, 11.0, 5.2) * bell(V, 2.1, 13.0)
    lobe = bell(U, -3.3, 8.6) * bell(V, -14.0, 6.2)
    q[:, 1] += region * (0.143 * V - 1.75 * lobe + 1.4 * bell(V, 4.0, 3.7) * bell(U, 1.0, 8.0))
    q[:, 2] += region * (0.087 * V + 3.3 * tragus - 1.3 * rim + 1.94 * lobe)
    # Balance the ears without symmetrising the facial expression.
    q[:, 0] += s * region * (2.7 * tragus + 2.7 * bowl + 1.14 * rim + 2.1 * lobe - 0.84 - 2.67 * s)
    # The antitragus rolls towards the lower edge of the concha.
    u = U + 3.0
    notch = bell(V, -6.7, 4.3) * bell(u, -0.35, 4.9)
    lobe_edge = bell(V, -16.4, 6.5) * bell(u, 0.85, 9.0)
    ridge = bell(V, 0.5, 7.7) * bell(u, 9.7, 3.24)
    q[:, 0] += s * region * (3.42 * notch + 1.08 * ridge + 1.8 * lobe_edge)
    q[:, 1] += region * (
        1.9 * notch - 0.32 * lobe_edge + 1.45 * bell(u, -5.0, 4.1) * bell(V, -16.0, 4.5)
    )
    q[:, 2] += region * (
        -0.77 * notch + 1.9 * lobe_edge + 1.31 * bell(u, -5.0, 5.4) * bell(V, -17.0, 5.3)
    )
    gentle(
        t,
        q,
        region
        * np.maximum.reduce(
            [0.72 * lobe_edge, 0.38 * notch, 0.41 * rim, 0.34 * bowl, 0.205 * bell(U, -1.2, 14.0)]
        ),
        6,
        0.42,
        0.17,
    )
    z0 = q[:, 2] + 54.1 - 2.69 * s
    base = region * bell(q[:, 1], 1562.0, 7.2)
    q[:, 1] -= base * (
        2.43 * bell(z0, 0.68, 7.13) - 0.80 * bell(z0, -6.8, 5.4) - 0.71 * bell(z0, 9.0, 5.2)
    )
    q[:, 2] -= base * 0.10 * z0
    gentle(t, q, 0.49 * base, 5, 0.41, 0.17)
    return q


def pad(v, t):
    q = v.copy()
    x, y, z = v.T
    h = ease((x - 50.0) / 10.0) * ease((1619.0 - y) / 12.0) * ease((y - 1549.0) / 10.0)

    def node(yy, zz, wy, wz):
        return h * bell(y, yy, wy) * bell(z, zz, wz)

    lobe = node(1562.0, -57.0, 7.1, 6.8)
    tip = node(1560.0, -48.0, 8.0, 6.4)
    front = node(1570.0, -63.0, 9.5, 6.5)
    groove = node(1576.0, -50.0, 10.0, 7.8)
    ridge = node(1579.0, -58.0, 8.0, 5.4)
    crown = node(1602.0, -54.0, 6.0, 10.0)
    q[:, 0] += 1.37 * lobe - 1.99 * tip + 2.81 * front - 2.25 * groove + 1.2 * crown
    q[:, 1] += -2.06 * lobe + 2.47 * tip + 1.7 * ridge + 0.75 * groove + 1.36 * crown
    q[:, 2] += 2.01 * front - 1.94 * ridge - 1.41 * tip + 0.18 * lobe
    gentle(t, q, np.maximum.reduce([lobe, tip, 0.65 * front, 0.41 * groove]), 9, 0.50, 0.15)
    notch = ease((abs(x) - 56.0) / 9.0) * bell(y, 1572.0, 4.8) * bell(z, -57.0, 7.5)
    gentle(t, q, 0.61 * notch, 11, 0.49, 0.105)
    q[:, 0] += np.sign(x) * 1.7 * notch
    return q


def cap(v, t):
    x, y, z = v.T
    q = v.copy()
    L = ease((y - 1565.0) / 35.0) * ease((1658.0 - y) / 37.0) * ease((-z - 105.0) / 41.0)
    front = bell(x, -2.0, 55.0) * L
    sideband = ease((abs(x) - 42.0) / 33.0) * bell(z, -85.0, 43.0)
    # Open a broken part above the bridge instead of a straight heavy fringe.
    q[:, 1] += 7.3 * front + 1.7 * L * np.sin(0.25 * x + 1.73)
    q[:, 2] -= 4.3 * front
    q[:, 0] -= 0.049 * (x + 5.0) * sideband
    nape = ease((z + 40.0) / 45.0) * ease((1646.0 - y) / 63.0)
    q[:, 1] += 5.1 * nape
    q[:, 2] += 2.9 * nape
    # Tuck the tiny front flap behind the upper helix.
    lift = bell(y, 1604.0, 10.2) * bell(z, -58.0, 9.1) * ease((x - 48.0) / 15.0)
    q[:, 0] -= 6.4 * lift
    q[:, 1] += 10.5 * lift
    q[:, 2] -= 4.6 * lift
    return repair(v, t, q, 0.225)
