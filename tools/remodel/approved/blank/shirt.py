"""Recessed placket and the two drops of a high, dirty shirt collar."""

import numpy as np
from pupils.shape import bell, ease
from wraith import bind, stitch
from wraith.linen import grid


def front(coat):
    body = coat[0].reshape(-1, 69, 3)
    left = body[6:16, -1]
    right = body[6:16, 0]
    # Turn the open V into the inset shirt. The last stitch meets
    # the closed sweater, so fan the narrowest stitch to a single tip.
    u = np.linspace(-1.0, 1.0, 13)[None, :]
    a = (1.0 + u) * 0.5
    i = np.arange(len(left))[:, None]
    q = (1.0 - a[..., None]) * left[:, None] + a[..., None] * right[:, None]
    x, y, z = q.transpose(2, 0, 1)
    hem = 1.0 - u**2
    pleat = ease((9.0 - i) / 5.0)
    y += hem * pleat * (25.0 - 1.74 * u - 4.53 * bell(u, 0.04, 0.16))
    z += (1.0 - u**6) * ease((10.0 - i) / 3.0) * (7.74 + 3.34 * np.sin(3.92 * u) * pleat)
    z -= (19.8 - 6.47 * bell(i, 1.0, 1.87)) * hem * pleat
    z -= hem * pleat * (1.71 * bell(x, -3.13, 6.1) - 1.35 * bell(x, 10.0, 3.0))
    v = q.reshape(-1, 3)
    f = grid(len(q), len(q[0]) - 1)[:, ::-1]
    j = np.arange(len(v) - len(q[0]), len(v) - 1)
    f = np.vstack([f, np.c_[j, j + 1, np.full(len(j), len(v))]])
    v = np.vstack([v, body[16, 0]])
    uv = stitch.island(q, 1660.0, 1861.0, 519.0, 753.0)
    uv = np.vstack([uv, [1761.0 / 2048.0, 773.0 / 1024.0]])
    return v, f, uv, *bind.trunk(v)


def cuff():
    a = np.linspace(0.0, 2.0 * np.pi, 37)[None, :]
    c, s = np.cos(a), np.sin(a)
    i = np.arange(5)[:, None]
    drop = np.array([0.0, 11.0, 19.0, 27.0, 38.0])[:, None]
    u = drop / 38.0
    nick = 13.0 * bell(a, 4.35, 0.149) + 9.07 * bell(a, 5.77, 0.15) + 4.39 * bell(a, 2.8, 0.27)
    zig = 1.91 * np.sin(7.0 * a + 0.77) + 2.41 * np.sin(17.0 * a + 1.2)
    y = 935.0 - drop + 4.0 * s + u * u * (nick + zig)
    room = 1.46 * bell(a, 0.71, 0.43)
    d = 0.92 * np.sin(6.0 * a + 1.12 * i) + 1.31 * np.cos(4.0 * a - 0.74 * i)
    x = -198.0 + 1.73 * u - (22.96 + room + u * 4.93 + d * u) * c
    z = -31.0 - 3.1 * u + (33.42 + room + u * 5.63 + d * u) * s
    q = np.stack([x, y, z], axis=2)
    q[:, -1] = q[:, 0]
    v = q.reshape(-1, 3)
    f = grid(5, 36)
    j = np.tile([16, 17, 18, 0], (len(v), 1))
    w = np.tile([1.0, 0.0, 0.0, 0.0], (len(v), 1))
    return v, f, stitch.island(q, 1661.0, 2037.0, 930.0, 1017.0), j, w


def tail(coat):
    edge = coat[0].reshape(-1, 69, 3)[-1]
    a = np.linspace(0.0, 2.0 * np.pi, 69)
    v = edge.copy()
    v[:, 1] = 924.0 + 3.74 * np.sin(4.0 * a + 0.63) + 1.42 * np.sin(17.0 * a - 0.53)
    v[:, 1] += 6.2 * np.sin(2.0 * a + 0.8)
    v[:, 0] *= 0.992
    v[:, 2] *= 0.966
    inner = edge.copy()
    inner[:, 0] *= 0.976
    inner[:, 2] *= 0.952
    q = np.stack([inner, 0.483 * inner + 0.517 * v, v])
    q[1:, :, 0] += np.sin(a) * (1.33 * np.sin(a * 21.0) - 0.61 * np.cos(a * 7.0))
    q[1, :, 2] -= np.cos(a) * (1.96 * np.sin(a * 13.0) + 1.52)
    q[:, -1] = q[:, 0]
    w = q.reshape(-1, 3)
    return (
        w,
        grid(len(q), 68)[:, ::-1],
        stitch.island(q, 1660.0, 2037.0, 864.0, 917.0),
        *bind.trunk(w),
    )
