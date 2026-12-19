"""The X02 brow pitches down towards a raised cheek and a tight, uneven smile."""

import numpy as np
from pupils.shape import bell, ease, gentle, repair


def canthus(x):
    a = abs(x)
    return 45.86 + 0.065 * (a - 32.0) + 0.26 * np.sign(x) - 0.33 * bell(a, 24.0, 6.0)


def eyes(v, t, balls, f):
    from faculty.face import globe
    from pupils.eyes import fit_dome

    out = balls.copy()
    for side in [-1.0, 1.0]:
        m = balls[:, 0] * side > 0.0
        faces = (np.cumsum(m) - 1)[f[m[f].all(1)]]
        u = globe(balls[m], faces)
        x = 31.64 * side
        c = np.array([x, canthus(x), -72.71])
        out[m] = fit_dome(v, t, c, u, faces, 13.83)
    return out


def ears(v, t):
    x, y, z = v.T
    a = abs(x)
    b = ease((a - 61.0) / 18.0) * ease((z + 38.0) / 18.0) * ease((48.0 - z) / 19.0)
    b *= ease((y + 29.0) / 17.0) * ease((84.0 - y) / 18.0)
    e = b * ease((a - 72.0) / 11.0)
    p = v.copy()
    p[:, 0] -= np.sign(x) * (1.72 * b + e * (4.75 + 0.126 * (y - 38.0)))
    p[:, 1] += b * (4.75 - 0.17 * (y - 32.0) + 0.6 * np.sign(x))
    p[:, 2] -= b * (2.15 + 0.26 * np.maximum(y - 46.0, 0.0))
    gentle(t, p, 0.51 * e * ease((abs(y - 35.0) - 9.0) / 11.0), 4)
    concha = bell(z, 4.0, 6.6) * bell(y, 31.0, 7.1)
    yfold = bell(z, 6.4 - 0.27 * (y - 35.0), 2.73) * bell(y, 41.0, 11.0)
    rim = bell(z, 13.8 - 0.033 * (y - 39.0) ** 2, 2.45) * bell(y, 40.0, 14.0)
    tragus = bell(z, -6.0, 3.6) * bell(y, 29.0, 5.0)
    p[:, 0] += np.sign(x) * e * (-1.49 * concha + 1.73 * yfold - 1.54 * rim + 1.46 * tragus)
    p[:, 2] -= e * (0.81 * bell(z, 2.0, 9.7) * bell(y, 22.0, 6.4))
    return p


def pose(v, t):
    q = ears(v, t)
    x, y, z = v.T
    a = abs(x)
    sign = np.sign(x)
    front = ease((-z - 32.0) / 32.0)
    # Arc the lids over the globe. Keep the inner corners lower than
    # the outer canthi, with a raised lid on the stretched side.
    d = a - 32.0
    h = y - 45.92 - 0.128 * d
    socket = ease((29.0 - abs(d)) / 17.0) * ease((23.0 - abs(h)) / 15.0) * ease((-z - 41.0) / 21.0)
    q[:, 0] += sign * socket * 0.189 * d
    q[:, 1] += socket * (0.68 * h * bell(h, 0.0, 6.4) - 0.053 * d + 0.31 * sign)
    low = bell(q[:, 1], 42.61 + 0.061 * d, 4.47)
    upper = bell(q[:, 1], 49.16 + 0.061 * d, 3.41)
    under = bell(a, 32.0, 7.96)
    q[:, 1] += socket * low * (1.53 - 2.38 * under - 0.35 * sign)
    q[:, 1] += socket * upper * (-1.18 + 1.67 * under - 0.3 * sign)
    q[:, 2] -= socket * (low * 0.69 + upper * 0.89)
    # Sink the marked ridge over the nose into a human frontal curve.
    arch = bell(y, 63.0, 12.0) * front
    brow = bell(y, 55.0 + 0.21 * (a - 17.0), 7.0) * front * ease((62.0 - a) / 17.0)
    q[:, 1] += brow * (-2.26 + 5.1 * ease((a - 15.0) / 26.0) - 0.85 * sign) + 1.36 * brow
    q[:, 2] += arch * (8.39 - 1.62 * bell(a, 39.0, 16.0))
    q[:, 2] -= brow * (0.91 + 1.45 * bell(a, 24.0, 8.0))
    ridge = bell(y, 62.0, 19.0) * ease((-z - 87.0) / 11.0)
    q[:, 2] += ridge * (2.08 * bell(a, 1.0, 4.55) - 1.74 * bell(a, 7.1 + 0.23 * (y - 57.0), 4.2))
    crown = bell(y, 111.0, 17.0) * front
    q[:, 2] -= (6.28 + 1.86 * bell(a, 5.0, 34.0)) * crown
    q[:, 2] += front * (7.41 * bell(y, 94.0, 17.0) - 2.11 * bell(y, 123.0, 12.0))
    q[:, 2] += front * bell(y, 65.0, 16.0) * (2.06 + 2.85 * bell(a, 37.0, 17.0))
    q[:, 2] += front * bell(y, 54.0, 4.75) * bell(a, 22.0, 11.0) * 3.51
    gentle(t, q, 0.47 * ease((y - 88.0) / 32.0) + 0.37 * arch * ease((y - 51.0) / 14.0), 4)
    # Bridge between the sockets, short soft tip, two tilted nasal wings.
    nose = front * ease((31.0 - a) / 13.0)
    q[:, 2] -= nose * (
        4.27 * bell(y, 39.0, 9.0) * bell(a, 1.0, 12.0)
        + 1.23 * bell(y, 24.0, 10.0) * bell(a, 8.0, 5.0)
    )
    q[:, 2] += nose * (
        1.41 * bell(y, 7.0, 12.0) * bell(a, 0.0, 9.0)
        - 1.63 * bell(y, 3.0, 5.1) * bell(a, 14.0, 4.2)
    )
    q[:, 0] += nose * (0.135 * x * bell(y, 4.0, 8.2) * bell(a, 11.0, 10.0))
    q[:, 1] += nose * bell(y, 3.0, 9.0) * (1.41 * bell(a, 10.0, 6.2) - 0.58 * np.cos(0.18 * x))
    # Narrow hollow behind the cheekbone where the fissures converge.
    cheek = front * bell(y, 14.0 - 0.101 * x, 18.0) * bell(a, 52.0, 23.0)
    jaw = (
        ease((28.0 - y) / 47.0)
        * ease((y + 91.0) / 39.0)
        * ease((a - 28.0) / 33.0)
        * ease((27.0 - z) / 48.0)
    )
    temple = front * bell(a, 68.0, 17.0) * bell(y, -7.0, 19.0)
    q[:, 2] += jaw * (1.83 + 0.021 * x) - 2.63 * cheek
    q[:, 0] -= sign * (3.79 * jaw + 2.34 * temple)
    chin = bell(y, -67.0, 13.0) * ease((45.0 - a) / 27.0) * front
    q[:, 2] += 1.36 * chin
    q[:, 1] -= 1.57 * chin
    # Blend the last two rows of the cheek into the ridge beside the smile.
    wing = ease((a - 29.0) / 16.0) * ease((11.0 - y) / 29.0) * ease((y + 81.0) / 18.0) * front
    side = ease((a - 46.0) / 16.0) * front * ease((68.0 - y) / 25.0)
    gentle(t, q, 0.34 * wing + 0.36 * side + 0.26 * chin, 4)
    q = recess(q)
    settle(q, t)
    shorten_jaw(q)
    return repair(v, t, q, 0.31)


def shorten_jaw(q):
    x, y, z = q.T.copy()
    a = abs(x)
    short = ease((-y - 43.0) / 33.0) * ease((-z - 32.0) / 32.0)
    q[:, 1] += short * (7.87 + 1.1 * bell(a, 0.0, 12.0))
    q[:, 0] += np.sign(x) * short * 2.66 * bell(a, 21.0, 13.0)
    q[:, 2] -= short * 1.57 * bell(a, 16.0, 19.0)
    # The jaw should sit behind the mobile lower lip even in the tilted view.
    valley = bell(y, -51.0 + 0.027 * x, 3.4) * ease((-z - 81.0) / 9.0) * ease((35.0 - a) / 13.0)
    q[:, 2] += valley * 1.34
    q[:, 2] -= 0.96 * bell(y, -42.0 + 0.14 * x, 2.1) * ease((-z - 86.0) / 9.0)
    bulge = bell(a, 24.0, 15.0) * bell(y, 58.2 + 0.17 * (a - 23.0), 5.3) * ease((-z - 47.0) / 30.0)
    q[:, 2] -= 2.62 * bulge
    q[:, 1] -= 0.69 * bulge
    q[:, 2] += (
        1.31
        * bell(y, 66.73 + 0.14 * (a - 23.0), 3.21)
        * bell(a, 26.0, 18.0)
        * ease((-z - 47.0) / 31.0)
    )
    q[:, 2] -= 1.43 * bell(y, 27.0, 13.0) * bell(a, 42.0, 15.0) * ease((-z - 50.0) / 22.0)


def settle(q, t):
    x, y, z = q.T.copy()
    a = abs(x)
    front = ease((-z - 31.0) / 31.0)
    # Round the angle beside the masseter. Keep the hook of the lip sharp.
    side = (
        ease((a - 34.0) / 10.0)
        * ease((y + 81.0) / 21.0)
        * ease((8.0 - y) / 13.0)
        * ease((-z - 7.0) / 13.0)
    )
    brow = ease((y - 51.0) / 11.0) * front
    gentle(t, q, 0.55 * side + 0.36 * brow, 4, 0.57, 0.29)
    # Pull the soft alae up over the nostrils and form the two philtrum columns.
    nose = ease((-z - 93.0) / 9.0)
    aperture = bell(a, 9.7, 4.32) * bell(y, 0.28 - 0.158 * (a - 11.0), 3.11) * nose
    contour = bell(a, 15.2, 4.34) * bell(y, 3.23 + 0.164 * (a - 11.0), 4.37) * nose
    q[:, 1] += 0.61 * aperture - 0.57 * contour
    q[:, 2] += 1.72 * aperture - 0.88 * contour
    q[:, 2] += nose * bell(y, -11.0, 5.4) * (0.57 * bell(a, 0.0, 3.0) - 0.42 * bell(a, 4.52, 3.12))
    q[:, 2] -= 0.64 * bell(a, 2.0, 9.0) * bell(y, 5.0, 5.0) * nose
    # A shallow furrow follows the higher side of the smile, not a
    # continuous notch across the lit part of the cheek.
    line = -0.95 * (a - 21.0) - 1.23 - 0.19 * x
    crease = front * ease((a - 18.0) / 8.0) * ease((45.0 - a) / 8.0) * (1.0 - 0.38 * np.sign(x))
    q[:, 2] += crease * (1.35 * bell(y, line, 4.1) - 1.22 * bell(y, line + 6.2, 6.0))
    q[:, 2] -= front * 0.81 * bell(a, 26.0, 13.0) * bell(y, 13.0, 14.0)
    # Broad, shallow tendon below the eye with a fine ridge at the orbital rim.
    delta = y - 39.1 - 0.016 * (a - 31.0) ** 2
    orbit = front * ease((51.0 - a) / 14.0) * ease((a - 12.0) / 10.0)
    q[:, 2] += orbit * (0.76 * bell(delta, -3.89, 2.21) - 0.73 * bell(delta, -0.38, 3.12))
    q[:, 2] -= front * bell(a, 39.0, 19.9) * bell(y, 23.0, 10.0) * 1.61
    q[:, 0] += np.sign(x) * front * bell(a, 26.0, 9.4) * bell(y, -62.0, 16.0) * 1.71
    q[:, 1] -= front * 0.91 * bell(y, -69.0, 8.0) * bell(a, 19.0, 9.0)
    # Break up the point where the brows used to meet.
    q[:, 2] += front * 1.73 * bell(a, 18.0, 10.0) * bell(y, 56.3 + 0.25 * (a - 21.0), 4.16)
    q[:, 2] -= front * 0.72 * bell(a, 7.4, 3.46) * bell(y, 51.0, 7.25)


def recess(q):
    # The lip, its two margins and both rows of teeth share this field.
    x, y, z = q.T
    r = q.copy()
    h = 6.64 * ease((8.0 - y) / 27.0) - 1.38 * bell(y, -53.0, 6.0)
    r[:, 2] += h * ease((-z - 41.0) / 26.0) * ease((67.0 - abs(x)) / 36.0)
    r[:, 2] -= 1.96 * bell(y, -69.0, 12.0) * ease((-z - 66.0) / 23.0) * bell(x, 0.0, 23.0)
    return r
