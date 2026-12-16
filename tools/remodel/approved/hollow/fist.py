"""Flex the fingers into the palm with the thumb opposing the proximal phalanges."""

import numpy as np
from pupils.shape import bell, ease, unit
from scipy.interpolate import CubicSpline
from wraith import manus


def joint_curve(o, k):
    if k == 4:
        pts = np.array(
            [
                o,
                [201.6, 929.0, -62.7],
                [197.6, 918.0, -75.8],
                [188.5, 904.0, -78.8],
                [177.7, 893.0, -70.51],
                [171.7, 887.7, -54.67],
                [179.93, 883.0, -36.3],
            ]
        )
    else:
        u = [1.0, 1.04, 0.955, 0.846][k]
        local = np.array(
            [
                [0.0, 0.0],
                [-3.6, -8.4],
                [-12.21, -15.2],
                [-22.6, -19.43],
                [-31.96, -19.63],
                [-39.74, -15.6],
                [-44.16, -6.88],
                [-44.11, 2.91],
                [-40.16, 11.54],
                [-33.72, 18.2],
                [-27.66, 20.96],
            ]
        )
        xy = o[:2] + local * u
        pull = np.linspace(0.0, 1.0, len(xy))
        xy[:, 0] += [12.0, 11.06, 8.74, 6.44][k] * ease((pull - 0.5) / 0.59)
        xy[:, 1] -= 1.72 * ease((pull - 0.77) / 0.23)
        xy[:, 1] += ease((pull - 0.13) / 0.29) * (3.15 - 6.11 * ease((pull - 0.48) / 0.46)) * u
        xy[:, 0] += np.sin(pull * np.pi) ** 3 * 2.53
        z = (
            o[2]
            + (xy[:, 0] - o[0]) * (-0.112)
            + np.linspace(0.0, [-2.1, -0.85, -0.74, -1.56][k], len(xy))
        )
        z += [4.95, 1.74, -2.79, -6.47][k] * ease(pull / 0.39)
        pts = np.c_[xy, z]
    d = np.r_[0.0, np.linalg.norm(np.diff(pts, axis=0), axis=1).cumsum()]
    return CubicSpline(d / d[-1], pts, axis=0, bc_type="natural")


def curl(palm, k):
    o = palm.mean(0)
    p = joint_curve(o, k)
    t = np.array(
        [0.075, 0.145, 0.243, 0.356, 0.423, 0.496, 0.579, 0.661, 0.741, 0.83, 0.9, 0.961, 0.989]
    )
    if k in [1, 4]:
        t = np.sort(np.r_[t, 0.193])
    if k == 4:
        a, b = manus.frames(p, t, k)
    else:
        d = unit(p.derivative()(t))
        a = unit(np.cross([0.112, 0.0, 1.0], d))
        b = np.cross(d, a)
    phi = (np.arange(14)[None, :] - 2.0) * np.pi / 7.0
    c = np.cos(phi)
    s = np.sin(phi)
    h = t[:, None]
    scale = [1.0, 1.033, 0.965, 0.88, 1.14][k]
    joint = bell(h, 0.436, 0.073) + 0.74 * bell(h, 0.73, 0.053)
    thick = scale * (
        9.43 - 2.28 * h + 1.96 * bell(h, 0.0, 0.167) + 0.72 * joint + 0.54 * bell(h, 0.87, 0.083)
    )
    wide = scale * (8.71 - 1.11 * h + 0.67 * joint)
    if k == 4:
        thick += 8.33 * bell(h, 0.16, 0.24) + 2.32 * bell(h, 0.43, 0.15)
        wide += 6.61 * bell(h, 0.17, 0.27)
    x = thick * c * (1.0 + 0.119 * (1.0 - c * c))
    x -= 0.44 * bell(h, 0.875, 0.088) * ease((c - 0.17) / 0.78)
    z = wide * s * (1.0 + 0.039 * (1.0 - s * s))
    taper = 1.0 - 0.52 * ease((h - 0.895) / 0.099)
    q = (
        p(t)[:, None, :]
        + (a[:, None, :] * x[:, :, None] + b[:, None, :] * z[:, :, None]) * taper[:, :, None]
    )
    q[0] += 0.32 * ((palm - o) - (q[0] - p(t[0])))
    return q, p(1.009)


def place(v, t, side):
    # Vary the angle of the wrists, keeping each thumb outside its fist.
    pos = v.copy()
    x, y, z = pos.T.copy()
    theta = (0.31 - 0.065 * side) * (0.62 + 0.38 * ease((997.0 - y) / 99.0))
    flex = ease((978.0 - y) / 73.0)
    u = x - 227.0 + 8.86 * flex
    w = z + 31.0
    pos[:, 0] = side * (225.1 + 0.99 * u * np.cos(theta) + w * np.sin(theta) + 10.89 * flex)
    pos[:, 2] = -31.0 - 0.99 * u * np.sin(theta) + w * np.cos(theta) - 6.41 * flex + side * 2.82
    pos[:, 1] += 10.46 + side * 1.74 - 3.56 * ease((y - 967.0) / 42.0)
    return pos


def install(p):
    from meshutil import vertex_normals, weld
    from wraith.chart import install as surface

    v, t, uv, n, fields = manus.charts(curl)
    q = np.vstack([place(v, t, 1.0), place(v, t, -1.0)])
    f = np.vstack([t, t[:, ::-1] + len(v)])
    u, g, b = weld(q, f, 0.0002)
    surface(p, q, f, np.vstack([uv, uv]), vertex_normals(u, g)[b])
    x, y, z = q.T
    j = np.where(x[:, None] > 0.0, [7, 8, 9, 0], [16, 17, 18, 0])
    # The source's finger key rotates below the fingertips. Move the
    # clenched part of the fist as one piece, blending above the knuckles.
    wrist = ease((y - 948.0) / 58.0)
    grip = 0.29 * ease((946.0 - y) / 21.0)
    p["JOINTS_0"] = j
    p["WEIGHTS_0"] = np.c_[wrist, 1.0 - wrist - grip, grip, np.zeros(len(q))]
    return fields
