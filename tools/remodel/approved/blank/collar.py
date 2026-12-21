"""Cotton stand set into the cardigan's continuous neckline."""

import numpy as np
from pupils.shape import bell, ease
from wraith import bind, stitch
from wraith.linen import grid


def mouth(coat, insert):
    p = coat[0].reshape(-1, 69, 3)
    edge = insert[0][:13]
    # Clockwise from centre front. Include the six points on either
    # side where the top of the knit turns out into the V.
    return np.vstack([edge[6:12], p[6:0:-1, 0], p[0], p[1:7, -1], edge[1:7]])


def stand(coat, insert):
    rim = mouth(coat, insert)
    keys = [0, 3, 6, 9, 12, 20, 28, 38, 46]
    theta = [0, 0.267, 0.53, 0.67, 0.82, 1.20, 1.57, 2.43, np.pi]
    phi = np.linspace(0.0, 92.0, 93)
    u = np.interp(np.minimum(phi, 92.0 - phi), keys, theta)
    a = np.where(phi <= 46.0, u, -u)
    s, c = np.sin(a), np.cos(a)
    peak = 1503.0 + 25.6 * s * s + 29.7 * ease(-c)
    peak += 2.33 * np.sin(a * 6.0) - 3.6 * bell(a, 0.0, 0.31)
    lift = 1.0 - ease((u - 0.15) / 1.64)
    rise = peak - 22.1 - 7.0 * lift
    band = np.stack([62.1 * s, rise, -20.0 - c * 67.3], axis=1)
    q = [rim, band]
    for w, h, d in [
        (57.0, -7.0, 63.0),
        (57.0, -0.4, 63.0),
        (58.3, 1.0, 65.0),
        (61.0, 0.6, 68.0),
        (63.0, -2.1, 70.0),
        (65.0, -8.1, 71.0),
    ]:
        q.append(np.stack([(w + 3.5) * s, peak + h, -19.0 - c * (d + 4.7)], axis=1))
    q = np.stack(q)
    # Let the stand follow the hollow below the jaw. The shirt
    # points start above its turned edge, leaving the placket clear.
    q[1:, :, 2] += (2.2 - 4.9 * bell(abs(a), 0.43, 0.39)) * bell(a, 0.0, 0.93)
    q[1:, :, 1] += 3.01 * bell(a, 0.0, 0.69)
    q[:, -1] = q[:, 0]
    v = q.reshape(-1, 3)
    # Keep the sweater stitches at full density only on the base
    # and the two points. Remove hidden samples round the back.
    from hollow.rip import join

    row = np.arange(len(v)).reshape(len(q), 93)
    keep = np.r_[np.arange(21), np.arange(23, 72, 3), np.arange(72, 93)]
    rise = join(row[1], row[2, keep], row[0], keep)[:, ::-1]
    upper = row[2:, keep].ravel()[grid(len(q) - 2, len(keep) - 1)]
    f = np.vstack([grid(2, len(a) - 1), rise, upper])
    return v, f, stitch.island(q, 1660.0, 2038.0, 798.0, 853.0), *bind.trunk(v)


def points(stand, side):
    # The collar points are returned towards the shirt to cast a
    # fine dark line along the loose edge. Stagger the two tips.
    from scipy.interpolate import PchipInterpolator

    front = stand[0].reshape(-1, 93, 3)[-1]
    i = np.arange(1, 21)
    a = front[side * i].copy()
    a[:, 0] *= side
    landmarks = np.array(
        [
            (1, 13.0, 1469.0, -127.0),
            (3, 21.0, 1464.0, -124.0),
            (6, 34.0, 1449.0, -127.0),
            (10, 48.0, 1426.0, -128.3),
            (11, 51.0, 1424.0, -128.3),
            (12, 56.0, 1432.0, -126.0),
            (15, 68.0, 1459.0, -110.0),
            (18, 77.0, 1486.0, -81.0),
            (20, 76.0, 1499.0, -65.0),
        ]
    )
    b = PchipInterpolator(landmarks[:, 0], landmarks[:, 1:], axis=0)(i)
    b[:, 1] += side * (1.34 + 3.4 * bell(i, 10.0, 4.4))
    u = np.array([0.0, 0.28, 0.56, 0.837, 0.979, 1.0])[:, None, None]
    q = a + u * (b - a)
    d = np.sin(np.pi * u)
    q += d * np.stack(
        [
            2.84 + 2.64 * np.sin(i * 0.31),
            5.28 - 1.6 * bell(i, 11.0, 6.0),
            -9.64 - 1.29 * np.sin(i * 0.69),
        ],
        axis=-1,
    )
    q[:, :, 0] *= side
    q[-1, :, 1] -= 0.43
    q[-1, :, 2] += 1.21
    q[0] = front[side * i]
    f = grid(len(q), len(i) - 1)[:, ::side]
    v = q.reshape(-1, 3)
    uv = stitch.island(
        q, 1873.0, 2041.0, 519.0 if side == 1 else 659.0, 642.0 if side == 1 else 784.0
    )
    return v, f, uv, *bind.trunk(v)
