"""The girl at the glass. One skull, a still expression and the smile behind it."""

import numpy as np
from echo import shape
from hollow import enamel, grimace
from pupils.shape import bell, ease, gentle, repair
from tutor import snarl


def line(x, laughing):
    mid = (
        -31.58
        + 0.013 * x
        + 0.55 * bell(x, -6.06, 4.48)
        + 0.41 * bell(x, 6.38, 3.88)
        - 0.48 * bell(x, 0.22, 2.72)
    )
    if laughing:
        return mid - 0.84 + 0.0144 * x * x - 0.079 * x + 0.94 * bell(x, -19.0, 3.88)
    return mid - 0.00284 * x * x - 0.44 * bell(x, 16.2, 4.0)


def curve(i, theta, laughing):
    q = snarl.curve(i, theta)
    x, y, z = q.T
    # Smoothly replace the lip rings, leaving the outer edge on the same
    # face in both states. Outer frames share their connectivity.
    c = np.cos(theta)
    s = np.sin(theta)
    f = ease((i + 0.9) / 5.66) * ease((23.7 - i) / 4.91)
    pad = ease((i + 0.53) / 4.2) * ease((20.0 - i) / 4.0)
    wide, upper, lower, depth, sweep = snarl.SECTIONS[i]
    span = 1.168 if laughing else 0.88
    w = wide * c * span + 0.24
    x += f * (w - x)
    dip = bell(i, 11.0, 4.34)
    fullness = 1.0 - 0.138 * bell(x, 13.6, 6.5) + 0.14 * bell(x, -5.71, 8.31)
    slope = np.sign(s) * abs(s) ** 0.861
    lift = np.where(s > 0.0, upper, lower)
    scale = (1.06 + 0.23 * dip) if laughing else (0.972 - 0.829 * dip)
    ridge = (1.38 * bell(abs(x), 5.0, 3.18) - 0.81 * bell(x, 0.0, 2.83)) * np.maximum(s, 0.0) ** 2
    h = slope * lift * scale * fullness + (ridge - 0.56 * np.minimum(s, 0.0) ** 2) * bell(
        i, 5.0, 2.91
    )
    y += f * (line(x, laughing) + h - y)
    arc = (sweep + (3.06 if laughing else -1.67)) * c * c
    roll = depth + arc + 2.16 + np.minimum(s, 0.0) ** 2 * 1.91 + 1.09 * bell(x, -13.0, 7.14)
    z += pad * (roll - z)
    return q


def lip_rings(v, t, laughing):
    q, f, n = snarl.carve(v, t, lambda i, theta: curve(i, theta, laughing))
    if not laughing:
        # Close the wet line just beyond the lip. Use no teeth or hidden
        # throat in the shallower budget of the nearest reflection.
        k = n + 13 * snarl.STEPS
        row = k - snarl.STEPS + np.arange(snarl.STEPS)
        cap = np.array([[0.0, -31.7, -82.0]])
        f = np.vstack([f[f.max(1) < k], np.c_[np.roll(row, -1), row, np.full(snarl.STEPS, k)]])
        q = np.vstack((q[:k], cap))
    return q, f, n


def contours(v, t, n, laughing):
    q = shape.neck(shape.refine(v, t, n), t)
    x, y, z = q.T.copy()
    a = abs(x)
    side = np.sign(x)
    front = ease((-z - 20.0) / 37.0)
    # A narrow oval and a gradual return to the ear lobe. Keep the
    # cheek full under the orbit and the chin small, with a rounded end.
    jaw = bell(y, -31.0, 31.0) * ease((a - 22.0) / 31.0) * ease((9.0 - z) / 26.0)
    q[:, 0] -= side * jaw * (6.4 + bell(y, -47.0, 14.0) * 1.96)
    q[:, 2] += jaw * 3.58
    q[:, 1] -= jaw * 0.53
    chin = bell(y, -58.0, 19.0) * front * ease((43.0 - a) / 24.0)
    q[:, 2] += chin * 0.61
    q[:, 1] -= chin * 1.69
    brow = front * bell(y, 52.0, 11.3) * bell(a, 25.0, 24.3)
    q[:, 2] += brow * 1.47
    q[:, 1] += brow * (0.16 if laughing else 1.1)
    eyelid = front * bell(y, 41.0, 4.37) * bell(a, 31.0, 11.6)
    q[:, 1] += eyelid * (-1.3 if laughing else 0.76)
    nose = front * bell(y, 6.42, 15.71) * bell(a, 1.31, 11.34)
    q[:, 2] += nose * 3.81
    q[:, 1] += nose * 1.04
    q[:, 0] -= side * bell(a, 14.0, 7.0) * bell(y, -1.0, 8.4) * front * 0.85
    mouth = front * bell(y, -19.0, 16.34) * bell(a, 38.0, 11.3)
    q[:, 2] += mouth * (-2.64 if laughing else 1.41)
    q[:, 1] += mouth * (4.26 if laughing else -0.71)
    smooth = front * bell(y, -23.0, 22.0) * ease((a - 21.1) / 16.0) * (np.arange(len(q)) < n + 120)
    gentle(t, q, 0.58 * smooth + 0.31 * brow, 5, 0.53, 0.11)
    r = return_arc(q, t, n, laughing)
    return repair(r.copy(), t, r, 0.24)


def teeth(v, t):
    q, f = enamel.crowns()
    x, y, z = q.T
    h = y - grimace.center(x)
    z -= 0.0181 * x * x
    x *= 0.934
    y[:] = line(x, True) + 0.768 * h + 1.97 + 0.125 * np.maximum(-h, 0.0)
    z += 0.0162 * x * x + 7.04 + 1.1 * ease((-h - 0.37) / 1.2) + 0.42 * np.cos(0.264 * x + 0.62)
    return enamel.seat(v, t, q, f)


def return_arc(q, t, n, laughing):
    x, y, z = q.T.copy()
    side = np.sign(x)
    a = abs(x)
    # A gentler descent from the brow into the round tip. Separate
    # the alar crease from the bridge and roll the nostril inwards.
    nose = ease((-z - 71.0) / 18.0) * ease((26.0 - a) / 11.0)
    bridge = bell(y, 14.5, 9.73) * bell(a, 0.62, 8.71)
    wing = bell(y, 1.77, 5.63) * bell(a, 12.63, 3.92)
    bulb = bell(y, 4.0, 5.1) * bell(a, 3.18, 8.11)
    alar = bell(y, 1.0, 6.51) * bell(a, 16.9, 2.46)
    q[:, 2] += nose * (-3.71 * bridge - 1.33 * bulb + 3.46 * wing + 1.45 * alar)
    q[:, 1] += nose * (1.41 * wing + 0.61 * bulb)
    q[:, 0] -= nose * side * (1.21 * wing + 1.06 * alar)
    q[:, 2] += 2.73 * nose * ease((-z - 99.0) / 10.0) * bell(y, 3.4, 7.17)
    gentle(t, q, 0.57 * nose * bell(y, 4.3, 9.71), 4, 0.56, 0.09)
    x, y, z = q.T.copy()
    face = ease((-z - 26.0) / 36.0)
    # Vertically compress both lip rolls without narrowing the crease.
    # On the nearer face keep the corners touching. At the far side
    # the tissue is under tension, with one raised cheek.
    mouth = face * ease((44.0 - a) / 18.0) * bell(y, -31.6, 21.14)
    if not laughing:
        q[:, 1] -= mouth * 0.339 * (y - line(x, False))
        q[:, 2] += mouth * (1.51 + 1.24 * bell(y, -43.7, 9.1))
        q[:, 0] -= mouth * x * 0.112
    # Short rounded chin. Blend into the sides well behind the lips
    # so the return stays smooth in a three-quarter view.
    jaw = bell(y, -57.7, 24.8) * ease((15.0 - z) / 43.0)
    q[:, 0] -= side * jaw * ease((a - 17.0) / 21.0) * 3.51
    q[:, 2] -= jaw * ease((44.0 - a) / 28.0) * 2.34
    q[:, 1] += ease((-y - 11.0) / 63.0) * ease((-z - 5.0) / 33.0) * 13.47
    q[:, 1] += mouth * 1.17
    # Smooth strip running from the masseter to the back of the chin.
    sweep = bell(y, -40.0, 22.71) * ease((a - 18.0) / 17.0) * face
    gentle(t, q, 0.66 * sweep * (np.arange(len(q)) < n + 120), 6, 0.63, 0.089)
    # Keep the upper cheekbone and brow distinct from the side plane.
    width = ease((a - 44.0) / 25.0) * ease((y + 21.0) / 32.0) * ease((89.0 - y) / 39.0)
    q[:, 0] -= width * side * (3.7 + 1.91 * bell(y, 43.0, 21.0))
    neck = ease((-y - 1.0) / 41.0) * ease((z + 74.0) / 41.0) * ease((y + 121.0) / 54.0)
    q[:, 0] *= 1.0 - 0.173 * neck
    q[:, 2] += neck * (4.13 - 0.11 * z)
    # Fold each lobe into its root. Retain the arc of the helix above.
    lobe = (
        ease((a - 56.0) / 18.0)
        * ease((z + 47.0) / 29.0)
        * ease((44.0 - z) / 18.0)
        * bell(y, 9.1, 16.31)
    )
    q[:, 0] -= side * 5.72 * lobe
    q[:, 1] += 2.6 * lobe
    q[:, 2] += 1.09 * lobe
    q[:, 0] += side * 1.28 * bell(a, 56.0, 11.0) * face * bell(y, 21.0, 18.0)
    x, y, z = q.T.copy()
    # The tip projects most in the middle, fading into the base of
    # the columella and the upturned distal edge of the two wings.
    tip = ease((-z - 87.0) / 15.0) * ease((18.0 - a) / 11.0)
    q[:, 2] += tip * (4.18 * bell(y, -6.0, 4.54) - 1.8 * bell(y, 3.14, 4.92))
    q[:, 1] += tip * 1.63 * bell(y, -4.0, 9.02)
    q[:, 1] -= face * bell(y, 42.0, 3.16) * bell(a, 30.4, 11.77) * (0.81 if not laughing else 0.17)
    q[:, 1] += face * bell(y, 32.0, 3.81) * bell(a, 31.0, 10.5) * 0.31
    return q
