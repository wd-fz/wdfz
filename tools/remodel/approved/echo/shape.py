"""Smooth the cheek into the jaw below the temple. Local coordinates are millimetres."""

import numpy as np
from hollow.expression import ears
from pupils.shape import bell, ease, gentle, repair


def lid(x):
    return 37.45 + 0.042 * (abs(x) - 31.0) - 0.59 * np.sign(x) - 0.57 * bell(abs(x), 22.0, 5.1)


def brow(x):
    a = abs(x)
    return 50.4 + 0.176 * (a - 14.0) - 0.0121 * (a - 34.0) ** 2 - 0.47 * np.sign(x)


def sockets(q, v, t):
    x, y, z = v.T
    a = abs(x)
    sign = np.sign(x)
    front = ease((-z - 43.0) / 24.0)
    d = a - 32.17
    h = y - 37.88 - 0.138 * d
    orbit = ease((28.0 - abs(d)) / 17.0) * ease((23.0 - abs(h)) / 14.0) * front
    q[:, 0] += sign * orbit * (0.097 * d - 0.87)
    q[:, 1] += orbit * (0.40 * h * bell(h, 0.0, 6.81) - 0.031 * d - 0.45 - 0.45 * sign)
    bag = bell(h, -5.03, 4.6) * bell(d, 0.91, 12.47)
    q[:, 2] += orbit * (0.78 * bell(h, 0.0, 8.21) - 1.96 * bag)
    q[:, 2] += front * bell(y, 27.81 + 0.19 * d, 3.37) * bell(d, -1.93, 11.37) * 1.26
    # Split the high central bar into two short, low brows.
    arch = bell(y, 54.0, 13.6) * front
    q[:, 2] += arch * (6.94 - 1.26 * bell(a, 14.0, 11.34) - 1.94 * bell(a, 58.0, 12.1))
    low = bell(y, brow(x), 6.73) * front
    q[:, 2] -= low * (0.91 + 0.96 * bell(a, 19.3, 7.81))
    q[:, 1] += low * ease((67.0 - a) / 20.0) * (2.63 * ease((a - 17.0) / 31.0) - 1.39)
    crease = a - 0.23 * (y - 50.0)
    q[:, 2] += arch * (1.49 * bell(crease, 1.5, 4.32) - 1.64 * bell(crease, 7.1, 3.81))
    q[:, 2] += front * (3.86 * bell(y, 85.0, 16.3) - 3.17 * bell(y, 108.0, 17.31))
    gentle(t, q, 0.48 * ease((y - 44.0) / 11.3) * front * ease((77.0 - y) / 23.0), 4, 0.49, 0.23)


def nose(q, v, t):
    x, y, z = v.T
    a = abs(x)
    front = ease((-z - 48.0) / 26.0) * ease((31.0 - a) / 11.0)
    bridge = bell(y, 23.1, 12.44) * bell(a, 1.0, 8.23)
    q[:, 2] += front * (1.32 * bridge - 1.8 * bell(y, 36.14, 10.64) * bell(a, 1.61, 13.2))
    # Lift one ala at the exposed canine; roll the tip over the
    # septum with a slight turn to the opposite side.
    wing = bell(y, 1.14, 7.21) * bell(a, 13.81, 6.02)
    tip = bell(y, 4.41, 9.14) * bell(a, 0.0, 12.51)
    q[:, 0] += front * (np.sign(x) * wing * 1.83 - 0.91 * tip)
    q[:, 1] += front * (wing * (0.96 - 0.099 * x) - 2.14 * tip)
    q[:, 2] += front * (4.27 * tip - 1.66 * wing - 2.43 * bell(y, 4.0, 6.66) * bell(a, 6.4, 5.8))
    q[:, 2] += front * 2.14 * bell(y, -0.73, 3.69) * bell(a, 9.71, 3.64)
    q[:, 2] -= front * bell(y, 18.0, 15.1) * bell(a, 11.72, 5.43) * 0.94
    gentle(t, q, 0.74 * front * bell(y, 5.0, 17.86) * bell(a, 0.5, 19.3), 5, 0.57, 0.19)


def cheeks(q, v, t, n):
    x, y, z = v.T
    a = abs(x)
    side = np.sign(x)
    front = ease((-z - 25.0) / 33.0)
    # A lifted cheek on the open side of the mouth. Carry its volume
    # under the eye and round the transition behind the cheekbone.
    lift = front * bell(y, 4.21 - 0.127 * x, 24.0) * bell(a, 43.1, 17.3)
    q[:, 1] += lift * (1.93 - 0.027 * x)
    q[:, 2] -= lift * (2.61 - 0.047 * x)
    nasolabial = a - 21.3 + 0.43 * (y + 9.0) - 0.0047 * (y + 8.0) ** 2
    pull = front * bell(y, -13.0, 17.0)
    q[:, 2] += pull * (1.58 * bell(nasolabial, 1.09, 3.11) - 1.44 * bell(nasolabial, 7.6, 6.21))
    cheek = bell(a, 52.0, 18.7) * bell(y, -19.8, 24.0) * ease((-z - 9.0) / 34.0)
    q[:, 2] -= 5.17 * cheek
    q[:, 0] += side * 1.16 * cheek
    cheekbone = ease((a - 43.0) / 24.0) * bell(y, 17.0, 27.0) * front
    q[:, 0] -= side * cheekbone * 2.94
    q[:, 2] += cheekbone * 1.68
    angle = (
        ease((a - 37.0) / 24.0)
        * ease((6.0 - y) / 33.0)
        * ease((y + 77.0) / 19.0)
        * ease((31.0 - z) / 48.0)
    )
    q[:, 0] -= side * angle * 3.19
    gentle(t, q, 0.42 * angle + 0.43 * cheekbone + 0.19 * cheek, 6)
    # Recess both lip rims from the nose tip. Keep a curved chin
    # with a short, soft return towards the throat.
    oral = bell(y, -32.1, 26.2) * ease((49.0 - a) / 21.0) * ease((-z - 27.0) / 28.0)
    q[:, 2] += oral * (6.34 + 0.71 * ease((-y - 29.0) / 13.0))
    chin = front * bell(y, -62.0, 17.3) * ease((46.0 - a) / 29.0)
    q[:, 2] += chin * 1.71 + front * 1.71 * bell(y, -52.0, 5.91) * bell(a, 3.0, 19.0)
    q[:, 1] -= chin * 2.26
    q[:, 0] += side * chin * 1.39 * bell(a, 18.3, 8.41)
    corner = front * bell(y, -41.2, 22.0) * bell(a, 36.0, 18.0)
    q[:, 2] -= 3.14 * corner
    q[:, 1] -= 1.77 * corner
    mask = (
        (np.arange(len(v)) < n)
        * ease((7.0 - y) / 21.0)
        * ease((y + 86.0) / 13.0)
        * ease((a - 23.0) / 17.0)
    )
    gentle(t, q, 0.39 * mask + 0.27 * chin, 4)


def refine(v, t, n):
    q = ears(v, t)
    x, y, z = v.T
    a = abs(x)
    ear = (
        ease((a - 65.0) / 13.0)
        * ease((z + 34.0) / 26.0)
        * ease((47.0 - z) / 21.0)
        * bell(y, 25.0, 37.0)
    )
    q[:, 0] -= np.sign(x) * ear * (3.41 + 1.83 * bell(y, 36.0, 17.0))
    q[:, 1] += ear * (0.086 * (y - 31.0) - 4.02)
    q[:, 2] -= ear * 2.41
    q[:, 0] -= np.sign(x) * ease((a - 44.0) / 31.0) * (2.64 + 1.89 * bell(y, 52.0, 27.0))
    gentle(t, q, 0.42 * ease((y - 67.0) / 23.0), 5)
    sockets(q, v, t)
    nose(q, v, t)
    cheeks(q, v, t, n)
    lower_face(q, t, n)
    soften(q, t)
    blend_cheek(q, t, n)
    brow_arc(q, t)
    return repair(v, t, q, 0.28)


def eyes(v, t, balls, f):
    from faculty.face import globe
    from pupils.eyes import fit_dome

    out = balls.copy()
    for side in [-1.0, 1.0]:
        mask = balls[:, 0] * side > 0.0
        tris = (np.cumsum(mask) - 1)[f[mask[f].all(1)]]
        axes = globe(balls[mask], tris)
        x = 31.48 * side
        c = np.array([x, lid(x), -71.21])
        k = np.array([1.39, 1.0, 1.0])
        out[mask] = fit_dome((v - c) / k, t, np.zeros(3), axes, tris, 13.71) * k + c
    return out


def lower_face(q, t, n):
    x, y, z = q.T.copy()
    side = np.sign(x)
    a = abs(x)
    front = ease((-z - 18.0) / 42.0)
    # Full lower cheeks with a short, round chin. Keep the hollow
    # below the eye separate from the fold pulled up by the smile.
    jaw = bell(y, -30.13, 26.7) * ease((a - 24.0) / 25.0) * ease((13.0 - z) / 28.0)
    q[:, 0] += side * jaw * (7.84 - 1.88 * bell(a, 44.0, 9.31))
    q[:, 2] -= jaw * 5.78
    q[:, 1] -= jaw * 1.28
    mass = bell(y, -29.6, 25.71) * bell(a, 40.3, 12.21) * front
    q[:, 2] -= mass * (6.96 - 0.033 * x)
    q[:, 0] += side * mass * 1.6
    inner = bell(y, -29.4, 16.0) * bell(a, 25.31, 7.3) * front
    q[:, 2] += inner * 2.62
    buccal = bell(y, -5.13, 14.43) * bell(a, 50.0, 16.7) * front
    q[:, 2] -= 4.63 * buccal
    q[:, 0] += side * 1.53 * buccal
    crescent = bell(y, -51.3, 13.64) * bell(a, 34.9, 14.1) * front
    q[:, 1] -= crescent * 2.48
    q[:, 2] -= crescent * 4.99
    chin = bell(y, -69.1, 11.3) * bell(a, 1.0, 21.8) * front
    q[:, 2] += chin * 2.89
    q[:, 1] += chin * 2.49
    q[:, 2] -= front * bell(y, -43.0, 10.2) * bell(a, 13.4, 21.0) * 1.03
    blend = (
        ease((a - 24.0) / 15.0)
        * ease((y + 74.0) / 22.0)
        * ease((26.0 - y) / 26.0)
        * ease((24.0 - z) / 36.0)
    )
    gentle(t, q, 0.51 * blend + 0.41 * chin, 5, 0.6, 0.11)
    gentle(t, q, 0.42 * mass * (np.arange(len(q)) < n + 120), 3)


def soften(q, t):
    x, y, z = q.T.copy()
    a = abs(x)
    front = ease((-z - 51.0) / 28.0)
    nose = bell(a, 4.0, 14.37) * bell(y, -1.0, 9.1) * front
    q[:, 2] += 1.58 * nose
    q[:, 1] += 2.24 * nose
    q[:, 2] -= front * bell(y, 2.0, 7.71) * bell(a, 8.31, 6.96) * 1.77
    q[:, 0] += front * np.sign(x) * bell(y, 4.2, 8.73) * bell(a, 13.0, 5.7) * 1.73
    groove = front * bell(y, 2.11, 7.09) * bell(a, 15.0, 5.7)
    q[:, 2] -= 2.1 * groove
    q[:, 1] -= 0.41 * groove
    under = front * bell(y, -4.9, 5.67) * bell(a, 8.0, 12.0)
    q[:, 2] += 1.46 * under
    gentle(t, q, 0.71 * nose + 0.36 * groove + 0.27 * under, 4, 0.66, 0.13)
    front = front * ease((61.0 - a) / 16.0)
    center = bell(a, 1.0, 14.2)
    q[:, 2] += front * center * bell(y, 30.4, 16.7) * 2.12
    q[:, 2] -= front * bell(y, 24.1, 11.16) * bell(a, 21.0, 12.0) * 1.26
    ridge = front * bell(y, 49.6, 8.2)
    q[:, 2] += ridge * 1.32
    q[:, 1] += ridge * 0.81
    gentle(t, q, 0.48 * ridge * ease((y - 42.0) / 8.0), 4)
    ear = (
        bell(y, 26.0, 32.0)
        * ease((a - 63.0) / 12.0)
        * ease((z + 28.0) / 22.0)
        * ease((48.0 - z) / 17.0)
    )
    q[:, 0] -= np.sign(x) * 3.17 * ear
    q[:, 2] += 2.46 * ear


def blend_cheek(q, t, n):
    x, y, z = q.T.copy()
    front = ease((-z - 32.0) / 33.0)
    a = abs(x)
    # Recess the corner into the arc of the cheek instead of pinching
    # it against the teeth. The lower rim keeps its own little roll.
    jaw = front * bell(y, -35.9, 28.7)
    q[:, 2] += jaw * (3.41 * bell(a, 23.0, 8.39) + 11.24 * bell(a, 42.7, 13.62))
    q[:, 2] += front * bell(y, -14.0, 23.0) * bell(a, 46.0, 15.1) * 3.26
    rim = bell(a, 26.0, 7.14) * bell(y, -23.1, 19.36) * front
    q[:, 2] += rim * 0.93
    q[:, 0] += np.sign(x) * jaw * bell(a, 53.0, 10.21) * 1.61
    gentle(t, q, 0.48 * jaw * ease((a - 23.0) / 12.0), 5)
    zone = front * bell(y, -28.4, 18.0) * bell(a, 26.0, 9.0)
    gentle(t, q, zone * 0.47 * (np.arange(len(q)) < n + 180), 4)
    # Smooth the break where the bridge meets the eye socket.
    bridge = bell(a, 5.0, 12.0) * bell(y, 20.0, 9.0) * front
    q[:, 2] += 1.42 * bridge
    q[:, 2] -= 1.68 * bell(y, 2.2, 4.83) * bell(a, 13.0, 4.8) * front
    gentle(t, q, bridge * 0.53, 4)


def shading(q, t, n, ring):
    """Soften reflected light on the return behind the lashes and lower lip."""
    from pupils.shape import normal, unit

    from .grimace import seam

    x, y, z = q.T
    h = y - lid(x)
    edge = (
        bell(h, -3.56, 4.8) * ease((19.71 - abs(abs(x) - 31.4)) / 7.34) * ease((-z - 48.0) / 16.0)
    )
    edge *= ease((0.79 - n[:, 2]) / 0.81)
    lip = bell(ring, 10.13, 3.9) * ease((seam(x) - y) / 3.73)
    m = edge * 2.13 + lip * 2.37
    outward = normal(q, t)
    for _ in range(20):
        dst = n.copy()
        dst[:, 2] -= m
        dst = unit(dst)
        dot = np.sum(outward * unit(dst[t].mean(1)), axis=1)
        if dot.min() > 0.129:
            return dst
        m[np.unique(t[dot <= 0.129])] *= 0.68
    raise ValueError("X05 lash normal")


def brow_arc(q, t):
    x, y, z = q.T.copy()
    a = abs(x)
    front = ease((-z - 35.0) / 34.0)
    d = a - 31.54
    h = y - 37.3 - 0.12 * d
    shape = ease((19.0 - abs(d)) / 6.21) * ease((13.0 - abs(h)) / 6.81) * front
    # Open the iris side under the upper lid, tapering the outer ends.
    lift = bell(d, 1.34, 10.4)
    q[:, 1] += shape * (0.55 * lift - 0.124 * d - 0.42 + 0.9 * bell(h, 2.61, 2.56) * lift)
    q[:, 1] -= 0.68 * shape * bell(h, -3.81, 2.66) * lift
    brow = bell(y, 49.6, 8.4) * bell(a, 26.2, 20.0) * front
    q[:, 1] += brow * (1.31 - 0.054 * d)
    q[:, 2] += brow * (1.29 - 0.07 * d)
    q[:, 2] -= 1.03 * bell(y, 23.0, 8.91) * bell(a, 40.0, 19.0) * front
    gentle(t, q, 0.39 * brow * ease((y - 42.0) / 6.0), 4)
    # Nose descends from the pinched bridge; form a small shadow
    # between the rounded tip and the lifted edge of each wing.
    pad = bell(a, 2.0, 9.61) * bell(y, 0.47, 8.24) * front
    q[:, 2] -= 5.49 * pad
    q[:, 1] -= 3.02 * pad
    ala = bell(a, 13.2, 5.51) * bell(y, 1.9, 6.24) * front
    q[:, 0] += np.sign(x) * 1.57 * ala
    q[:, 1] += ala * 0.66
    q[:, 2] -= 1.98 * ala
    q[:, 2] += 2.82 * bell(a, 9.02, 3.36) * bell(y, -4.66, 3.41) * front
    q[:, 2] += 1.76 * bell(a, 6.2, 10.1) * bell(y, -13.91, 5.11) * front
    gentle(t, q, 0.47 * pad + 0.26 * ala, 3, 0.63, 0.21)


def neck(v, t):
    # Rebuild the five lowest rings of the throat as nested ellipses.
    # The short return is below the shirt opening even in the high,
    # downward-looking camera used in the classroom.
    from faculty.topology import loops
    from meshutil import adjacency
    from pupils.shape import unit

    links = adjacency(t, len(v))
    loop = next(idx for idx in loops(t) if v[idx, 1].mean() < -108.0)
    seen = set()
    q = v.copy()
    blend = np.zeros(len(v))
    for centre, wide, deep, dz, strength in [
        (-125.0, 28.0, 26.0, 3.0, 1.0),
        (-98.0, 37.4, 34.4, 3.0, 1.0),
        (-76.0, 42.0, 39.3, 3.0, 1.0),
        (-56.0, 44.6, 41.2, 2.0, 0.95),
        (-36.0, 45.0, 43.6, 1.0, 0.67),
        (-19.0, 46.0, 45.0, 0.0, 0.29),
    ]:
        a = q[loop]
        phi = unit((a[:, [0, 2]] - [0.0, a[:, 2].mean()]) / [np.ptp(a[:, 0]), np.ptp(a[:, 2])])
        cut = phi * [wide, deep] + [0.0, 16.0 + dz]
        target = np.c_[cut[:, 0], centre - 55.0 + 0.31 * (a[:, 1] - a[:, 1].mean()), cut[:, 1]]
        q[loop] += strength * (target - a)
        blend[loop] = strength
        seen.update(loop)
        loop = sorted(set(links[list(loop)].nonzero()[1]) - seen)
    gentle(t, q, blend * 0.39, 4, 0.47, 0.11)
    _x, y, z = q.T
    z += 13.47 * ease((-y - 127.0) / 43.0) * ease((41.0 - z) / 44.0)
    return q
