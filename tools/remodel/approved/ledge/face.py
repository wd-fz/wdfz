"""Cheek, jaw, eye sockets and neck for the watcher's upward gaze."""

import numpy as np
from hollow.expression import ears
from pupils.shape import bell, ease, gentle, repair
from tutor import skull
from wraith import throat


def lid(x):
    d = abs(x) - 31.73
    return 45.46 + 0.133 * d + 0.46 * np.sign(x) - 0.39 * bell(d, -10.2, 4.6)


def brow(x):
    a = abs(x)
    return 57.11 + 0.324 * (a - 14.0) - 0.0157 * (a - 33.0) ** 2 + 0.51 * np.sign(x)


def planes(v, t, n):
    q = ears(v, t)
    x, y, z = v.T
    a = abs(x)
    side = np.sign(x)
    front = ease((-z - 33.0) / 34.0)
    ear = (
        ease((a - 65.0) / 13.0)
        * ease((z + 29.0) / 27.0)
        * ease((62.0 - z) / 28.0)
        * bell(y, 34.0, 46.0)
    )
    q[:, 0] -= side * ear * 2.7
    q[:, 1] += ear * (0.135 * (y - 31.0) - 0.84 * side)
    q[:, 2] -= ear * (1.43 + 1.79 * bell(y, 9.0, 12.1))
    # The forehead runs in one plane up from the contracted brow.
    q[:, 2] += front * (6.46 * bell(y, 84.0, 20.0) - 3.41 * bell(y, 111.0, 15.0))
    q[:, 0] -= side * front * ease((a - 35.0) / 33.0) * bell(y, 58.0, 30.0) * 3.42
    gentle(t, q, 0.53 * ease((y - 69.0) / 32.0), 6)
    skull.orbits(q, v, t)
    skull.nose(q, v)
    skull.cheeks(q, v, t, n)
    skull.planes(q, t)
    skull.fullness(q, t)
    skull.contour(q, t)
    return q


def glower(q, t):
    x, y, z = q.T.copy()
    a = abs(x)
    side = np.sign(x)
    front = ease((-z - 32.0) / 31.0)
    f = bell(a, 34.0, 18.0) * front
    eyes = bell(y - lid(x), 0.0, 10.3) * f
    q[:, 1] += eyes * (side * 0.31 + (y - lid(x)) * (0.27 + 0.14 * side))
    q[:, 2] -= eyes * (1.23 + 0.4 * side)
    line = brow(x)
    ridge = front * bell(y - line, 0.0, 8.1) * bell(a, 26.0, 22.0)
    q[:, 2] -= ridge * (3.9 + 2.11 * bell(a, 12.0, 9.4))
    q[:, 1] -= ridge * 2.56 * bell(a, 13.3, 13.0)
    q[:, 0] -= side * ridge * 0.61
    # Pinch the glabella; the inner ends of the brows rise in two
    # short strands and leave a deep vertical furrow between them.
    groove = a - 0.22 * (y - 60.0)
    q[:, 2] += (
        front * bell(y, 68.0, 12.0) * (1.7 * bell(groove, 0.0, 3.41) - 2.1 * bell(groove, 6.0, 4.7))
    )
    bag = f * bell(y - lid(x), -9.71, 6.48)
    q[:, 2] -= bag * 1.91
    q[:, 2] += f * bell(y - lid(x), -15.05, 4.1) * 1.41
    gentle(t, q, 0.38 * ridge + 0.27 * bag, 3)


def base(points, t, n):
    v = planes(points, t, n)
    glower(v, t)
    x, y, z = v.T.copy()
    a = abs(x)
    side = np.sign(x)
    front = ease((-z - 25.0) / 37.0)
    # A wide, blunt nose with a slight break on the bridge. The
    # nostrils sit behind the ball of the nose in three-quarter view.
    bridge = bell(a, 1.4, 12.0) * front
    tip = bell(y, 5.4, 9.31) * bridge
    wing = bell(y, 3.78, 6.87) * front * bell(a, 15.3, 6.27)
    v[:, 0] += (
        side * tip * 1.22
        + side * wing * 1.73
        + bridge * (1.54 * bell(y, 8.0, 13.0) - 0.66 * bell(y, 34.0, 9.0))
    )
    v[:, 2] -= tip * 5.52 + bridge * 3.83 * bell(y, 19.0, 14.0) + 1.81 * wing
    v[:, 1] -= tip * 3.24 + wing * 0.45
    v[:, 2] += front * bell(y, -0.7, 3.03) * bell(a, 10.83, 3.6) * 2.87
    pad = tip + wing
    gentle(t, v, 0.39 * pad, 3)
    # The cheeks are depleted below the oblique zygomatic arches.
    # Broaden the ramus again behind that hollow and keep a square chin.
    arch = bell(y, 17.3 + 0.15 * (a - 49.0), 15.0) * bell(a, 54.0, 15.5) * front
    dip = bell(y, -9.7, 14.52) * bell(a, 53.0, 16.2) * front
    jaw = bell(y, -40.0, 22.7) * bell(a, 54.0, 15.0) * ease((-z + 24.0) / 53.0)
    chin = bell(y, -68.41, 17.43) * front * ease((42.0 - a) / 23.0)
    v[:, 0] += side * (1.16 * arch - 2.34 * dip + 1.72 * jaw + 2.3 * chin * bell(a, 19.0, 10.0))
    v[:, 1] -= jaw * 5.23 + chin * 4.76
    v[:, 2] -= arch * 3.1 - dip * 3.27 + jaw * 2.71 + chin * 2.48
    v[:, 2] += front * bell(y, -48.0, 5.5) * bell(a, 5.0, 18.0) * 2.09
    gentle(t, v, 0.26 * jaw + 0.32 * chin + 0.37 * dip + 0.29 * arch, 4)
    finish(v, t)
    soften(v, t)
    compress(v)
    v = nape(throat.neck(v))
    return repair(points, t, v, 0.26)


def eyes(v, t, balls, f):
    from faculty.face import globe
    from pupils.eyes import fit_dome

    out = balls.copy()
    for side in [-1.0, 1.0]:
        idx = side * balls[:, 0] > 0.0
        tris = (np.cumsum(idx) - 1)[f[idx[f].all(1)]]
        axes = globe(balls[idx], tris)
        x = 31.75 * side
        center = np.array([x, lid(x), -73.4])
        scale = np.array([1.41, 1.0, 1.0])
        out[idx] = (
            fit_dome((v - center) / scale, t, np.zeros(3), axes, tris, 13.87) * scale + center
        )
    return out


def finish(v, t):
    x, y, z = v.T.copy()
    a = abs(x)
    side = np.sign(x)
    front = ease((-z - 48.0) / 37.0)
    cheek = ease((-z - 17.0) / 36.0)
    # Break up the outer ridge and smooth the medial underside
    # without rounding the waterline of the eye.
    ridge = cheek * bell(y, 64.0, 7.43)
    crease = front * bell(a, 21.0, 13.0) * bell(y, 55.0, 4.3)
    v[:, 2] += crease * 1.39 + ridge * bell(a, 37.0, 23.0) * 2.01
    v[:, 2] -= front * bell(y, 75.0, 12.0) * bell(a, 24.0, 31.0) * 3.46
    v[:, 2] += front * bell(y, 47.0, 7.3) * bell(a, 6.0, 7.9) * 1.83
    gentle(t, v, 0.59 * ridge + 0.34 * crease, 5, 0.63, 0.13)
    # Broaden the domes either side of the tip and lower the
    # columella, which leaves a short shadow under both nostrils.
    nose = front * bell(y, 4.0, 12.0) * bell(a, 6.0, 13.0)
    wing = front * bell(y, 1.0, 6.21) * bell(a, 14.0, 5.32)
    septum = bell(a, 1.0, 5.51) * bell(y, -4.32, 4.64) * ease((-z - 101.0) / 12.0)
    v[:, 1] -= 4.04 * septum + 1.98 * wing + 1.03 * nose
    v[:, 2] += nose * (2.77 * bell(a, 1.0, 4.89) - 1.57 * bell(a, 8.0, 4.35))
    v[:, 0] += side * (0.75 * nose + 0.56 * wing)
    v[:, 2] -= wing * 3.08
    v[:, 2] += 1.83 * bell(y, 19.0, 9.0) * bell(x, 1.0, 8.28) * front
    v[:, 2] += 1.84 * bell(a, 10.45, 3.0) * bell(y, -2.0, 3.9) * front
    gentle(t, v, 0.28 * nose + 0.37 * wing + 0.19 * septum, 4, 0.57, 0.18)
    # Full, square chin. Press the corners in and pull the
    # mentalis up towards the downturned lower lip.
    chin = bell(a, 18.0, 17.0) * bell(y, -66.0, 16.0) * front
    v[:, 0] += side * 2.18 * chin
    v[:, 1] += bell(a, 1.0, 18.0) * front * bell(y, -77.0, 8.0) * 3.62
    v[:, 1] -= 2.63 * chin + 0.94 * bell(a, 47.0, 18.0) * bell(y, -50.0, 19.0) * cheek
    v[:, 2] -= front * bell(y, -60.0, 14.0) * bell(a, 8.0, 21.0) * 3.95
    v[:, 2] -= 1.61 * chin + 2.01 * bell(y, -49.3, 7.82) * bell(a, 5.0, 21.0) * front
    v[:, 2] -= 1.84 * bell(y, -34.0, 18.0) * bell(a, 22.0, 12.0) * front
    v[:, 2] += 1.61 * bell(y, -29.0, 19.0) * bell(a, 3.0, 12.0) * front
    jowl = bell(y, -37.0, 27.0) * bell(a, 58.0, 21.0) * cheek
    v[:, 2] -= 2.7 * jowl
    gentle(t, v, 0.41 * jowl + 0.35 * chin, 4)


def soften(p, t):
    x, y, z = p.T.copy()
    a = abs(x)
    side = np.sign(x)
    f = ease((-z - 42.0) / 31.0)
    # Turn the lower brow into each socket along a rounded section.
    inner = f * bell(a, 17.6, 11.7) * bell(y, 54.0, 6.87)
    p[:, 2] += 5.72 * inner
    p[:, 1] += inner * 1.54
    bridge = f * bell(a, 8.3, 5.63) * bell(y, 31.0, 12.9)
    p[:, 2] -= 1.64 * bridge
    browline = f * bell(y, 59.4, 6.3) * bell(a, 32.0, 20.5)
    p[:, 2] -= browline * 0.47
    outer = f * bell(a, 47.1, 10.7) * bell(y, 48.0, 12.0)
    p[:, 2] += 1.8 * outer
    gentle(t, p, 0.53 * inner + 0.29 * browline + 0.32 * outer, 4, 0.58, 0.19)
    # Keep a ridge to either side of the nostril. Retract only the
    # low edge of both wings, so the nostril opens towards the floor.
    roots = ease((-z - 97.0) / 15.0)
    base = roots * bell(y, 0.0, 8.0)
    rim = bell(a, 15.8, 4.88)
    wing = bell(a, 10.1, 3.02)
    p[:, 2] += base * (0.61 + 3.57 * bell(a, 9.2, 5.6) + 3.25 * rim)
    p[:, 2] += roots * bell(y, -4.67, 3.84) * (2.27 * wing + 1.6 * rim)
    p[:, 2] -= roots * bell(y, 5.67, 5.2) * bell(a, 2.3, 6.12) * 1.45
    p[:, 1] += base * (1.12 * rim + 0.55 - 1.56 * bell(a, 2.1, 4.83))
    gentle(t, p, 0.51 * base * rim + 0.28 * base * wing, 4)
    p[:, 0] += side * f * bell(y, -4.0, 7.0) * rim * 0.92
    p[:, 2] -= f * bell(y, -15.29, 14.7) * bell(a, 9.0, 13.6) * 2.1
    # Hair and jaw have separate silhouettes; keep the earlobe
    # behind the angle of the jaw and roll out the forward helix.
    edge = bell(a, 77.0, 8.9) * bell(y, 29.0, 30.0) * ease((z + 18.0) / 21.0)
    p[:, 0] += side * edge * 1.46
    p[:, 1] += edge * 0.085 * (y - 34.0)
    p[:, 2] += 1.14 * edge
    gentle(t, p, 0.29 * edge, 2)


def compress(p):
    x, y, z = p.T.copy()
    a = abs(x)
    side = np.sign(x)
    gate = ease((-z - 55.0) / 29.0)
    # The hollow behind the mouth makes the corner of the jaw visible
    # in three-quarter view. Use a broad falloff under the ears.
    hollow = bell(a, 58.4, 21.0) * bell(y, -18.0, 34.0) * ease((-z + 2.0) / 42.0)
    lower = bell(a, 38.2, 17.0) * bell(y, -56.0, 16.0) * gate
    p[:, 0] -= side * (hollow * 3.26 + lower * 2.14)
    p[:, 2] += hollow * 3.8 + lower * 1.67
    p[:, 1] -= lower * 1.6
    # The lip corner turns upwards on the clenched side. Close the
    # inner fold without pulling either roll over the opposite lip.
    from . import lips

    h = y - lips.seam(x)
    middle = bell(a, 0.0, 24.0) * ease((-z - 73.0) / 18.0)
    p[:, 1] -= h * bell(h, 0.0, 6.23) * 0.42 * middle
    p[:, 2] -= 2.37 * middle * bell(h, -5.3, 4.8)
    p[:, 1] += (
        gate * bell(y, -35.0, 14.0) * (1.61 * bell(x, -17.0, 9.0) - 0.63 * bell(x, 12.0, 12.0))
    )
    # Deepen the crease along the alar wings, leaving the soft underside
    # at the same height as the point where it meets the cheek.
    fold = gate * bell(y, 3.41, 6.47)
    p[:, 2] -= fold * (2.46 * bell(a, 16.0, 3.81) - 2.18 * bell(a, 21.0, 2.51))
    p[:, 2] += gate * bell(y, 4.15, 6.8) * bell(a, 10.8, 2.97) * 2.08
    p[:, 1] -= fold * bell(a, 15.0, 4.36) * 1.22


def nape(v):
    # Follow the throat into the low neck of the undershirt. Taper the
    # hidden end so the jaw can pitch upwards without rotating it through
    # the shirt. Keep the sternomastoid above the collar at full thickness.
    q = v.copy()
    x, y, z = v.T
    q[:, 1] -= 39.0 * ease((-y - 93.0) / 51.0)
    q[:, 0] *= 1.0 - 0.265 * ease((-y - 64.0) / 65.0) * ease((z + 60.0) / 34.0)
    q[:, 2] -= ease((-y - 84.0) / 51.0) * (7.94 + 8.17 * ease((42.0 - z) / 22.0))
    return q
