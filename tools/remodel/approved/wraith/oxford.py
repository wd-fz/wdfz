"""Round cap-toe shoes, welt, stacked heel and instep."""

import numpy as np
from pupils.shape import bell, ease

from .linen import grid


def lasts():
    # Z from the toe, half width, sole, welt and upper ridge in mm.
    return np.array(
        [
            [-195.0, 9.0, 11.0, 26.0, 31.0],
            [-193.0, 22.0, 10.0, 25.0, 39.0],
            [-187.0, 34.0, 8.0, 23.0, 48.0],
            [-177.0, 44.0, 6.0, 21.0, 56.0],
            [-163.0, 51.0, 3.5, 19.0, 61.0],
            [-149.0, 54.0, 1.2, 17.0, 62.0],
            [-136.0, 56.0, 0.0, 16.0, 62.0],
            [-129.0, 56.0, 0.0, 16.0, 61.0],
            [-121.0, 56.0, 0.0, 16.0, 63.0],
            [-106.0, 56.0, 0.0, 16.0, 64.0],
            [-94.0, 55.0, 0.4, 17.0, 66.0],
            [-82.0, 54.0, 1.0, 18.0, 70.0],
            [-70.0, 52.0, 2.4, 20.0, 77.0],
            [-58.0, 50.0, 7.0, 23.0, 88.0],
            [-46.0, 48.0, 12.0, 26.0, 102.0],
            [-35.0, 46.0, 16.0, 29.0, 118.0],
            [-23.0, 44.0, 18.0, 32.0, 146.0],
            [-9.0, 43.0, 19.0, 34.0, 165.0],
            [1.0, 43.0, 19.0, 35.0, 173.0],
            [4.0, 43.0, 1.2, 35.0, 174.0],
            [9.0, 44.0, 0.0, 35.0, 174.0],
            [26.0, 45.0, 0.0, 35.0, 168.0],
            [44.0, 45.0, 0.0, 35.0, 141.0],
            [57.0, 43.0, 0.1, 35.0, 109.0],
            [68.0, 38.0, 0.4, 35.0, 93.0],
            [78.0, 28.0, 1.0, 35.0, 82.0],
            [83.0, 14.0, 2.0, 35.0, 71.0],
        ]
    )


def profile():
    z, r, h, s, d = lasts().T[:, :, None]
    rise = d - s
    side = np.arange(-12.0, 14.0)[None, :]
    k = abs(side).astype(int)
    # Six samples over the upper. Return at the projecting welt, then
    # step under the raised arch and along the rubber outsole.
    xx = np.array(
        [0.0, 0.225, 0.425, 0.612, 0.765, 0.878, 0.886, 0.88, 0.96, 1.0, 0.998, 0.975, 0.87, 0.0]
    )[k]
    yy = np.array(
        [
            1.0,
            0.963,
            0.888,
            0.742,
            0.504,
            0.237,
            0.089,
            0.0,
            0.0,
            -0.059,
            -0.155,
            -0.826,
            -0.975,
            -1.0,
        ]
    )[k]
    x = xx * r * np.sign(side)
    y = s + np.where(yy > 0.0, rise, s - h) * yy
    # Apply lace relief to the vamp only. The outsole must touch the floor.
    vamp = ease(yy / 0.66)
    y += (
        vamp * bell(abs(x), 19.0, 5.16) * ease((z + 120.0) / 26.0) * ease((-z - 11.0) / 43.0) * 3.11
    )
    y -= vamp * bell(x, 0.0, 13.0) * ease((z + 119.0) / 37.0) * ease((-z - 19.0) / 46.0) * 1.43
    # Slightly outside the line of the leg at the toe.
    x += 130.0 - 0.105 * z + 1.83 * bell(z, -93.0, 31.0)
    z = z + 0.0 * y
    return np.stack([x, y, z], axis=-1)


def core():
    q = profile()
    n, m = q.shape[:2]
    k = np.arange(m)
    f = grid(n, m)
    f = f // (m + 1) * m + f % (m + 1) % m
    a = len(q) * m
    caps = np.c_[k, np.roll(k, -1), np.full(m, a)]
    rear = caps[:, ::-1].copy()
    rear[rear != a] += m * (n - 1)
    rear[rear == a] += 1
    v = np.vstack(
        [q.reshape(-1, 3), q[0].mean(0) - [0.0, 0.0, 1.0], q[-1].mean(0) + [0.0, 0.0, 1.5]]
    )
    t = np.vstack([f, caps, rear])
    from pupils.shape import gentle

    gentle(t, v, ease((abs(v[:, 2] + 56.0) - 127.0) / 9.0) * 0.63, 2)
    return v, t


def cross_lace(v, t, first, last, reverse):
    from pupils.shape import unit

    from .insignia import seat

    s = np.linspace(0.0, 1.0, 6)
    x = (s - 0.5) * (40.0 if reverse else 39.0)
    z = first + (last - first) * (1.0 - s if reverse else s)
    x += 130.0 - 0.105 * z + 1.83 * bell(z, -93.0, 31.0)
    cloth = v[:, [0, 2, 1]] * [1.0, 1.0, -1.0]
    above = []
    for x0, z0 in zip(x, z):
        foot, _ = seat(cloth, t, x0, z0)
        above.append(-foot[2])
    lift = (6.41 if reverse else 1.97) if first > -71.0 else (4.74 if reverse else 0.69)
    y = np.array(above) + 1.78 + np.sin(s * np.pi) * lift
    path = np.c_[x, y, z]
    d = unit(np.gradient(path, axis=0))
    side = unit(np.cross(d, [0.0, 1.0, 0.0]))
    up = np.cross(side, d)
    width = np.array([0.57, 0.94, 1.0, 1.0, 0.94, 0.57])[:, None]
    q = np.stack(
        [
            path - width * (1.72 * side + 0.73 * up),
            path + 1.18 * width * up,
            path + width * (1.72 * side - 0.73 * up),
        ],
        axis=1,
    )
    t = grid(6, 3)
    t = t // 4 * 3 + t % 4 % 3
    t = np.vstack([t, [0, 1, 2], [15, 17, 16]])
    v = q.reshape(-1, 3)
    return v, t[:, ::-1]


def laces(v, t):
    yield cross_lace(v, t, -111.0, -111.0, False)
    for z in [-105.0, -85.0, -65.0]:
        for reverse in (False, True):
            yield cross_lace(v, t, z, z + 15.0, reverse)


def unwrap(v, t, w, h, uv, caps):
    from meshutil import vertex_normals

    # Cut the loop at the underside and keep the end caps independent.
    norm = vertex_normals(v, t)
    faces = t[: 2 * w * (h - 1)]
    col = faces % w
    indices, inv = np.unique(
        faces + (col == 0) * (np.ptp(col, axis=1)[:, None] > 1) * len(v), return_inverse=True
    )
    i = indices % len(v)
    base = uv[i // w, i % w + (indices >= len(v)) * w]
    V = [v[i]]
    N = [norm[i]]
    F = [inv.reshape(-1, 3)]
    U = [base]
    for j, coords in enumerate(caps):
        group = t[len(faces) + j * (w if w > 3 else 1) : len(faces) + (j + 1) * (w if w > 3 else 1)]
        ids, g = np.unique(group, return_inverse=True)
        F.append(g.reshape(-1, 3) + sum(map(len, V)))
        V.append(v[ids])
        N.append(norm[ids])
        U.append(coords)
    return np.vstack(V), np.vstack(F), np.vstack(U), np.vstack(N)


def shoe(shape=None):
    v, t = core()
    if shape is not None:
        shape(v)
    a = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(profile(), axis=0), axis=2).mean(1))]
    dx = np.array(
        [0.0, 6.0, 12.0, 18.0, 24.0, 30.0, 35.0, 39.0, 43.0, 47.0, 52.0, 57.0, 61.0, 73.0]
    )
    # Keep the seam along the lower flank, away from the polished cap.
    xs = np.r_[dx[12:0:-1] * -1.0, dx, dx[-1] + 12.0]
    xs = (xs - xs[0]) / (xs[-1] - xs[0]) * 144.0 + 4.0
    uv = np.stack(np.meshgrid(xs, 5.0 + 182.0 * a / a[-1]), axis=-1)
    alpha = np.arange(26) * 2.0 * np.pi / 26.0
    circle = np.vstack([np.c_[np.cos(alpha), np.sin(alpha)], [0.0, 0.0]])
    caps = [circle * [15.0, 17.0] + [172.0, 21.0], circle * [15.0, 18.0] + [172.0, 64.0]]
    yield unwrap(v, t, 26, 27, uv, caps)
    for q, f in laces(v, t):
        uv = np.stack(
            np.meshgrid(np.linspace(158.0, 187.0, 4), np.linspace(93.0, 151.0, 6)), axis=-1
        )
        tips = [np.array([[160.0, 163.0], [182.0, 163.0], [171.0, 175.0]])] * 2
        yield unwrap(q, f, 3, 6, uv, tips)


def weights(v):
    x, y, z = v.T
    j = np.where(x[:, None] > 0.0, [11, 12, 13, 0], [20, 21, 22, 0])
    toe = ease((-z - 77.0) / 91.0)
    ankle = ease((y - 112.0) / 79.0)
    return j, np.c_[ankle, (1.0 - ankle) * (1.0 - toe), (1.0 - ankle) * toe, np.zeros(len(v))]


def install(p, shape=None):
    from . import chart

    V = []
    T = []
    N = []
    U = []
    for q, f, tex, n in shoe(shape):
        T.append(f + sum(map(len, V)))
        V.append(q)
        U.append(tex)
        N.append(n)
    v = np.vstack(V)
    t = np.vstack(T)
    u = np.vstack(U)
    n = np.vstack(N)
    v = np.vstack([v, v * [-1.0, 1.0, 1.0]])
    t = np.vstack([t, t[:, ::-1] + len(n)])
    chart.install(p, v, t, np.vstack([u, u]) / 192.0, np.vstack([n, n * [-1.0, 1.0, 1.0]]))
    p["JOINTS_0"], p["WEIGHTS_0"] = weights(v)
