"""Joined seat and relaxed trouser legs. Coarse sweater stops at the hips."""

import numpy as np
from pupils.shape import bell, ease
from wraith import bind, stitch, trouser
from wraith.linen import grid

from . import stance


def seat(q, side):
    # End the inside seam just below the fly. The seam's points and
    # influences are shared with the opposite leg all the way round.
    row = np.arange(6)[:, None]
    j = np.arange(25)[None, :]
    phase = ((j - 10.0) % 24.0) * np.pi / 16.0
    front = np.cos(phase)
    s = np.sin(phase)
    h = 984.0 - 36.7 * row
    cx = 130.8 + 9.4 * bell(h, 872.0, 71.0)
    cz = 96.7 + 6.8 * bell(h, 875.0, 76.0)
    slip = 1.63 * np.sin(4.6 * phase + 0.018 * h) + 0.93 * np.sin(9.0 * phase - 0.16 * row)
    x = (cx + slip) * s
    z = 5.35 - front * (cz + slip)
    y = h + 2.3 * s * np.sin(6.75 * phase + 0.44 * row)
    v = np.stack([side * x, y, z], axis=2)
    v[:, [2, 10], 0] = 0.0
    v[:, [2, 10], 2] = 5.0 - np.array([-1.0, 1.0]) * cz
    v[:, [2, 10], 1] = h
    v[:, -1] = v[:, 0]
    q[:6] = v
    a = np.linspace(0.0, np.pi, 9)
    q[5, 2:11, 0] = 0.0
    q[5, 2:11, 1] = h[5, 0] - 23.4 * np.sin(a) ** 1.64
    q[5, 2:11, 2] = 5.0 + cz[5, 0] * np.cos(a)
    q[5, 2:11, 2] += 0.28 * np.sin(a)
    q[:5, 3:10] = q[5, 3:10]
    q[:5, 3:10, 1] = h[:5]
    # Shift the outer thigh into the long crease on the knee.
    outer = ((np.arange(25) - 10.0) % 24) < 17
    for i, w in [(5, 0.48), (4, 0.11)]:
        ids = np.flatnonzero(outer)
        ids = ids[(ids != 2) & (ids != 10)]
        q[i, ids] += w * (q[6, ids] - q[i, ids]) * [1.0, 0.0, 1.0]


def cloth(side):
    q = trouser.leg(side)[0][2:].copy()
    x, y, z = q.transpose(2, 0, 1)
    a = np.linspace(-np.pi, np.pi, q.shape[1])[None, :]
    s, c = np.sin(a), np.cos(a)
    # Wool breaks over the instep. Oblique alternating folds soften
    # towards the calf, with a shallower vertical crease at the knee.
    front = bell(a, 0.0, 0.36)
    knee = bell(y, 467.0, 94.0)
    low = bell(y, 201.0, 92.0)
    roll = bell(y, 133.0, 47.0)
    lateral = 27.7 * ease((924.0 - y) / 258.0) + (130.0 - stance.SPACING - 27.7) * ease(
        (602.0 - y) / 450.0
    )
    x -= side * lateral
    b = y + 19.7 * s - 14.46 * c + 12.3 * side
    tuck = bell(b, 256.0, 22.0) - 0.73 * bell(b, 228.0, 17.0) + 0.82 * bell(b, 178.0, 21.0)
    leg = y - 21.5 * s + 27.6 * c - 9.4 * side
    diagonal = (
        bell(leg, 396.0, 23.0) - 0.68 * bell(leg, 366.0, 24.0) + 1.07 * bell(leg, 214.0, 14.0)
    )
    fall = bell(b, 548.0, 25.0) - 0.67 * bell(b, 523.0, 21.0)
    d = 5.2 * tuck + 4.8 * diagonal + 4.3 * fall
    d -= 3.73 * knee + 1.56 * bell(y, 349.0, 72.0)
    d += front * bell(y, 588.0, 133.0) * 4.1
    x += side * s * (d - 2.06 * low)
    z -= c * d
    x -= side * 0.057 * z * ease((333.0 - y) / 207.0)
    y += 6.7 * roll + 1.95 * low * np.cos(a * 3.7 + side)
    # Ease the turn-up over the instep; behind, the cuff covers
    # the shaft almost to the heel. Wrinkles follow the outside seam.
    opening = ease((220.0 - y) / 101.0)
    x += side * (3.12 * s + 0.77 * c) * opening
    z -= (14.3 * c + 1.27 * s) * opening
    y -= opening * (34.0 - 0.24 * c + 3.26 * s * np.cos(3.0 * a + side))
    # Fold the back of the thigh along two diverging tension lines.
    # Retain a softer centre crease where the cloth pulls at the knee.
    pull = ease((z - 5.0) / 56.0) * bell(y, 643.0, 107.0)
    leg = y - 0.61 * (abs(x) - 84.0) + 7.0 * side + 3.65 * np.sin(a * 4.0)
    p = leg + 1.14 * (abs(x) - 93.0) - side * 9.6
    across = 9.2 * bell(leg, 660.0, 24.0) - 6.88 * bell(leg, 693.0, 22.0)
    across += 8.4 * bell(p, 597.0, 23.0) - 6.39 * bell(p, 626.0, 17.0)
    z += pull * across
    y += pull * (4.7 * np.sin(2.0 * a + 0.014 * y) - 4.5 * s)
    front = ease((-z - 12.0) / 47.0)
    plane = 5.1 * bell(leg, 724.0, 29.0) - 5.7 * bell(leg, 683.0, 26.0)
    press = 5.7 * bell(abs(x) - 0.11 * z, 75.0 + 8.0 * np.sin(y * 0.019 + side), 12.3)
    z -= front * bell(y, 621.0, 211.0) * (plane + press)
    q[:, -1] = q[:, 0]
    seat(q, side)
    # Arc across the inseam with a horizontal tangent at the split.
    # This keeps the two thighs distinct when the knees pass one
    # another without a sharp triangular shadow in front or behind.
    arc = np.array([0.32, 0.655])[:, None, None]
    leg = q[5] + arc * (q[6] - q[5])
    a = np.pi / 2.0 * arc[:, :, 0]
    knee = 1.0 - np.cos(a)
    shaped = q[5] + knee[..., None] * (q[6] - q[5])
    shaped[:, :, 0] = q[6, :, 0] * np.sin(a)
    w = ease((5.06 - abs(np.arange(25) - 6.0)) / 1.12)
    leg += (shaped - leg) * w[None, :, None]
    q = np.vstack([q[:6], leg, q[6:]])
    f = grid(len(q), 24).reshape(-1, 24, 2, 3)
    f[:5, 2:10] = -1
    # Put the diagonal on the long tension line when the trailing
    # leg bends, instead of folding the small wedge back into the seat.
    j = 5 * 25 + 1
    f[5, 1] = [[j, j + 25, j + 26], [j, j + 26, j + 1]]
    f = f.reshape(-1, 3)
    return q, f[f[:, 0] >= 0, ::-side]


def weights(v, side):
    x, y, z = v.T
    j, w = trouser.weights(v, side)
    crotch = ease((y - 745.0) / 26.0) * ease((84.0 - abs(x)) / 67.0)
    across = ease((x + 54.0) / 108.0)
    inner = w[:, 1] * crotch * (1.0 - across if side == 1 else across)
    j[:, 3] = 19 if side == 1 else 10
    w[:, 1] -= inner
    w[:, 3] = inner
    # Match both sides of the seat above the hips and follow the
    # waistband of the sweater. No knee influence reaches this high.
    mask = y > 819.0
    j2, w2 = bind.trunk(v[mask])
    if side == 1:
        middle = w[mask][:, [0, 2, 1, 3]]
    else:
        middle = w[mask][:, [0, 2, 3, 1]]
    j[mask] = j2
    w[mask] = middle + (w2 - middle) * ease((y[mask, None] - 819.0) / 108.0)
    # Let the hem lift with the boot. Fade its influence into the
    # shin so the top folds still respond to the bent knee.
    flex = ease((176.0 - y) / 82.0)
    j[y < 180.0, 1] = 12 if side == 1 else 21
    w[:, 1] += w[:, 2] * flex
    w[:, 2] *= 1.0 - flex
    return j, w


def ease_seam(q):
    from scipy.ndimage import gaussian_filter

    sub = q[4:11, :, :].copy()
    L = 25
    sub[0, 3:10] = sub[1, 3:10]
    sub[0, 3:10, 1] += 36.0
    for step in range(3):
        target = gaussian_filter(sub, (0.73, 0.79, 0.0), mode="nearest")
        i, j = np.mgrid[:7, :L]
        blend = (
            bell(j, 6.0, 6.55)
            * ease((7.0 - abs(j - 6.0)) / 3.0)
            * ease((i + 0.1) / 1.0)
            * ease((6.0 - i) / 2.0)
        )
        blend *= 0.77
        blend[1, 2:11] = 0.0
        sub += (target - sub) * blend[..., None]
    q[5:11] = sub[1:]
    q[:, -1] = q[:, 0]


def pieces():
    for side, x in [(1, 1102.0), (-1, 1376.0)]:
        q, f = cloth(side)
        ease_seam(q)
        v = q.reshape(-1, 3)
        yield v, f, stitch.island(q, x, x + 260.0, 502.0, 1016.0), *weights(v, side)
