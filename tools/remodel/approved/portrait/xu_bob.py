"""Fit the two sides of the bob to the part, ear and nape on the original 70 × 109 grid."""

import numpy as np
from finish_mesh import bell, ease, unit
from portrait.condition import constrain
from portrait.hair import closest
from scipy.interpolate import CubicSpline, PchipInterpolator
from scipy.ndimage import gaussian_filter, gaussian_filter1d
from scipy.optimize import minimize

from .xu_mesh import chart as grid


def xyz(key, u):
    a = np.array(key)
    return PchipInterpolator(a[:, 0], a[:, 1:], extrapolate=True)(np.clip(u, a[0, 0], a[-1, 0]))


def silhouette(P):
    q = P.copy()
    r, c = np.mgrid[:70, :109]
    a = np.minimum(c, 108 - c)
    # Outer sweep either side of the part, through the temples and down the nape.
    for side in (1, -1):
        sl = slice(0, 55) if side == 1 else slice(108, 53, -1)
        U = P[:, sl].copy()
        heights = [
            [18, 81, 79, 79],
            [25, 96, 91, 88],
            [31, 104, 100, 96],
            [36, 109, 105, 98],
            [42, 112, 108, 103],
            [47, 114, 109, 105],
            [51, 112, 108, 104],
            [57, 109, 105, 99],
            [61, 104, 95, 94],
            [64, 100, 88, 89],
            [67, 81, 73, 75],
        ]
        edge_p = [
            [17, -9, -113],
            [19, 1, -113],
            [23, 17, -110],
            [27, 25, -110],
            [32, 31, -113],
            [35, 41, -103],
            [38, 59, -87],
            [41, 72, -58],
            [45, 74, -36],
            [48, 72, -31],
            [52, 69, -28],
            [57, 63, -28],
            [62, 60, -30],
            [65, 59, -29],
            [67, 58, -26],
        ]
        edge_n = [
            [17, 9, -113],
            [19, 18, -110],
            [23, 34, -110],
            [27, 49, -100],
            [31, 59, -85],
            [34, 70, -63],
            [36, 84, -28],
            [38, 86, -6],
            [41, 78, 10],
            [45, 73, 14],
            [48, 71, 10],
            [52, 70, -4],
            [57, 68, -16],
            [62, 67, -20],
            [65, 65, -18],
            [67, 64, -14],
        ]
        Xr = xyz(heights, np.arange(70))
        coords = xyz(edge_p if side == 1 else edge_n, np.arange(70))
        for k in range(18, 68):
            ex, ez = coords[k]
            radius = Xr[k, 0 if side == 1 else 1]
            last = Xr[k, -1]
            # Move the side apex towards the front as the lock folds behind the ear.
            mid = xyz([(17, 31), (26, 27), (33, 24), (44, 21), (54, 23), (61, 24), (67, 22)], k)[0]
            depth = xyz(
                [
                    (17, -15, -12),
                    (26, -23, -17),
                    (32, -31, -9),
                    (37, -27, 20),
                    (43, 2, 39),
                    (49, 20, 39),
                    (57, 17, 29),
                    (62, 17, 22),
                    (67, 16, 16),
                ],
                k,
            )[0 if side == 1 else 1]
            midz = max(ez + 15.0, depth)
            # Rounded cut edge, followed by a horizontal ellipse over the shoulder.
            zz = xyz(
                [(17, 4.0), (19, 7.0), (26, 8.0), (35, 8.0), (42, 10.0), (56, 14.0), (67, 9.0)], k
            )[0]
            extent = radius - ex
            end_width = min(5.0, 0.14 * extent)
            inner = min(2.22, 0.12 * extent)
            value = xyz(
                [
                    [0, ex - inner, ez + zz],
                    [1, ex - inner - 0.1, ez + 0.5 * zz],
                    [2, ex - inner * 0.63, ez + 0.18 * zz],
                    [4, ex + end_width, ez],
                    [4 + 0.24 * (mid - 4), ex + 0.4 * extent, ez + 0.016 * (midz - ez)],
                    [4 + 0.55 * (mid - 4), ex + 0.765 * extent, ez + 0.19 * (midz - ez)],
                    [4 + 0.82 * (mid - 4), ex + 0.961 * extent, ez + 0.56 * (midz - ez)],
                    [mid, radius, midz],
                    [mid + 0.22 * (54 - mid), radius * 0.951, midz + 0.382 * (last - midz)],
                    [mid + 0.48 * (54 - mid), radius * 0.742, midz + 0.724 * (last - midz)],
                    [mid + 0.73 * (54 - mid), radius * 0.435, midz + 0.93 * (last - midz)],
                    [54, 0.0, last],
                ],
                np.arange(55),
            )
            U[k, :, 0] = value[:, 0] * side
            U[k, :, 2] = value[:, 1]
        q[18:68, sl] = U[18:68]
    # Extend 100 upper columns to both edges, including the old superposed lip.
    for k in range(18):
        data = P[k, 4:105].copy()
        q[k] = CubicSpline(np.arange(101), data)(np.linspace(0.0, 100.0, 109))
        q[k, :, 0] -= (
            np.minimum(9.5, 0.13 * np.ptp(data[:, 0]))
            * bell(k, 12.0, 6.0)
            * bell(a[k], 0.0, 20.0)
            * ease(k / 6.0)
        )
        q[k, :, 0] *= 1.0 + 0.065 * ease((k - 4.0) / 8.0)
        q[k, :, 1] -= 2.35 * bell(a[k], 0.0, 1.5) * ease((k - 0.1) / 6.0)
        q[k, :, 2] += 4.05 * bell(a[k], 0.0, 1.5) * ease((k - 5.0) / 9.0)
    return q


def floor(q):
    R, C = np.mgrid[:70, :109]
    a = np.minimum(C, 108 - C)
    s = 1.0 - 2.0 * ease((C - 33.0) / 45.0)
    # Break the edge at the ends of groups of locks. Lift the exposed ear side.
    loc = np.sin(0.77 * C + 0.094 * R) + 0.52 * np.cos(1.62 * C - 0.124 * R) + 0.3 * np.sin(0.21 * C)
    guide = xyz(
        [
            (17, 1650),
            (21, 1634),
            (26, 1616),
            (31, 1598),
            (36, 1580),
            (41, 1564),
            (46, 1547),
            (51, 1530),
            (56, 1512),
            (61, 1490),
            (65, 1474),
            (67, 1467),
        ],
        np.arange(70),
    )[:, 0]
    mix = ease((R - 14.0) / 7.0)
    q[:, :, 1] += mix * (guide[:, None] - q[:, :, 1])
    q[:, :, 1] += (4.0 - 3.5 * s + 2.43 * loc + 1.94 * np.sin(0.47 * C)) * ease((R - 58.0) / 9.0)
    tip = ease((R - 60.0) / 7.0) * ease((12 - a) / 7.0)
    q[:, :, 1] += tip * (guide[:, None] + 4.0 - 3.5 * s - q[:, :, 1]) * 0.71
    q[:, :, 2] -= tip * 5.4 * ease((4.8 - a) / 4.8)
    return q


def inside(q):
    length = gaussian_filter(q[-3], (2.1, 0), mode="nearest")
    q[68] = q[67] * [0.92, 1.0, 0.92]
    q[68, :, 1] += 2.2
    q[69] = (0.73 * q[67] + 0.27 * length) * [0.862, 1.0, 0.833]
    q[69, :, 1] = 1485.0 + 0.45 * (length[:, 1] - 1470.0)
    a = np.abs(np.arange(109) - 54)
    q[68, :, 2] += 5.2 * ease((a - 36.0) / 11.0)
    q[68, :, 1] -= 3.7 * ease((a - 39.0) / 15.0)
    q[69, :, 2] += 8.0 * ease((a - 30.0) / 18.0) + 3.0 * ease((a - 42.0) / 8.0)
    q[69, :, 0] += 2.0 * np.sign(q[69, :, 0]) * ease((a - 35.0) / 12.0)
    tip = ease((a - 44.0) / 6.0)
    q[68, :, 1] += tip * (q[67, :, 1] - 4.8 - q[68, :, 1])
    q[68, :, 2] += tip * (q[67, :, 2] + 3.3 - q[68, :, 2])
    q[69, :, 2] += tip * (q[67, :, 2] + 14.0 - q[69, :, 2])
    q[69, :, 0] -= tip * 3.0 * np.sign(q[69, :, 0])
    for side in (1, -1):
        s = slice(None, None, side)
        u = q[:, s]
        for k in range(61, 70):
            mix = ease((k - 61.0) / 5.0)
            t = np.arange(4, 0, -1) / 4.0
            dz = 2.2 * t * (0.6 + 0.4 * t)
            r = u[k, 4] - np.c_[side * 1.5 * t, (t - 0.45) * 0.35, -dz]
            u[k, :4] += mix * (r - u[k, :4])
    return q


def parting(q, P):
    # Raise both sides of the part in the direction normal to the skull.
    q[0] = q[1] * 0.24 + q[0] * 0.76
    for i in range(18):
        width = np.linalg.norm(q[i, 5] - q[i, -6])
        centre = 0.5 * (q[i, 0] + q[i, -1])
        outer = unit(centre - np.array([-5.0, 1590.0, 0.0]))
        edge = 0.5 * (q[i, 5] + q[i, -6])
        centre -= outer * (np.dot(centre - edge, outer) + min(5.0, 0.198 * width))
        q[i, 0] = q[i, -1] = centre
        for side in [1, -1]:
            for j in range(1, 5):
                q[i, 54 + (j - 54) * side] = centre + (q[i, 54 - 49 * side] - centre) * (j * 0.186)
    q[0, 4] = [-5.10569, 1702.63355, -9.92632]
    q[1, 3] = [-4.55112, 1702.29064, -14.75608]
    q[1, 4] = [-4.45926, 1702.28329, -15.03839]
    q[2, 3] = [-3.76106, 1701.27636, -21.46546]
    return q


def rows(q):
    for side in [1, -1]:
        u = q[:, ::side]
        for k in range(64, 70):
            target = u[k, 4] + np.arange(4, 0, -1)[:, None] * (u[k, 4] - u[k, 5]) * 0.44
            u[k, :4] += min(1.0, (k - 63.0) / 3.0) * (target - u[k, :4])
    return q


def optimise(v, t, q):
    idx = (t.min(1) // 109 >= 61) & ((t.min(1) % 109 < 13) | (t.min(1) % 109 > 94))
    t = t[idx]
    index = np.unique(t)
    pos = q[index].copy()
    local = np.searchsorted(index, t)

    def area(p):
        a, b, c = p[local].transpose(1, 0, 2)
        return np.cross(b - a, c - a)

    base = area(v[index])
    ref = unit(base)
    N = unit(area(pos))
    target = (t.min(1) // 109 >= 65) & ((t.min(1) % 109 < 9) | (t.min(1) % 109 >= 99))
    N[target] = [0.0, -1.0, 0.0]
    initial = np.linalg.norm(area(pos), axis=1)
    size = np.linalg.norm(base, axis=1)

    def loss(x):
        p = pos + x.reshape(-1, 3)
        g = x.reshape(-1, 3).copy()
        f = area(p)
        mag = np.maximum(0.00001, np.linalg.norm(f, axis=1))
        val = 0.5 * x @ x
        for normal, cos, proj, mult in [
            (ref, 0.062, size * 0.023, 1.0),
            (N, 0.11, initial * 0.037, 1.0),
        ]:
            sign = (f * normal).sum(1)
            diff = sign - np.maximum(cos * mag, proj)
            bad = diff < 0
            opposite = p[local[bad][:, [1, 2, 0]]] - p[local[bad][:, [2, 0, 1]]]
            u = normal[bad] - cos * unit(f[bad]) * (cos * mag > proj)[bad, None]
            gradient = np.cross(opposite, u[:, None, :])
            k = 1.0e4 * mult / np.maximum(0.5, initial[bad]) ** 2
            val += 0.5 * np.sum(k * diff[bad] ** 2)
            np.add.at(g, local[bad], (k * diff[bad])[:, None, None] * gradient)
        return val, g.ravel()

    m = minimize(
        loss, np.zeros(pos.size), jac=True, method="L-BFGS-B", options=dict(maxiter=1380, ftol=1.0e-11)
    )
    print(m.message, m.fun, m.nit)
    delta = m.x.reshape(-1, 3)
    f = area(pos + delta)
    print(
        "facing min",
        np.min((unit(f) * ref).sum(1)),
        (unit(f) * N).sum(1).min(),
        "peak",
        np.linalg.norm(delta, axis=1).max(),
    )
    q[index] += delta


def comb(q):
    r, c = np.mgrid[:70, :109]
    d = 54.0 - abs(c - 54.0)
    # Circular sections meet at the crown, then turn around each ear.
    grad = ease((r - 6.0) / 7.0) * ease((33.0 - r) / 12.0) * (0.42 + 0.58 * ease((d - 2.0) / 10.0))
    acc = ease((r - 27.0) / 7.0) * ease((56.0 - r) / 13.0) * ease((d - 4.0) / 11.0)
    ref = gaussian_filter(q, (3.3, 1.3, 0), mode="nearest")
    q[:, :, :] += ((grad * 0.98 + acc * 0.88)[:, :, None]) * (ref - q)
    q[:, :, 2] -= bell(r, 15.2, 3.1) * (bell(d, 16.0, 10.0) * 5.6 + 1.14)
    q[:, :, 1] += bell(r, 15.0, 4.6) * bell(d, 17.0, 9.0) * 1.98
    # The underside rises up behind the nape and is visible through the side opening.
    d = d[-1]
    step = ease((d - 15.0) / 10.0)
    theta = (54.0 - c[-1]) / 54.0 * 2.1
    target = np.stack(
        (-3.0 + 82.0 * np.sin(theta), 1539.0 + 2.0 * np.cos(theta), 2.0 + 80.0 * np.cos(theta)), axis=1
    )
    q[-1] += step[:, None] * (target - q[-1])
    return q


def roots(q):
    # Narrow fan and a shorter lip at the part. Close the gap above the forehead.
    for side in (1, -1):
        u = q[:, ::side]
        r, c = np.mgrid[:70, :109]
        for k in range(4, 18):
            span = 4.0 - 3.42 * ease((k - 4.0) / 4.0)
            axis = np.array([0.0, 4.0, 11.0, 21.0, 33.0, 54.0, 108.0])
            j = PchipInterpolator(
                axis, [0.0, span, 11.0 - 0.66 * (4.0 - span), 19.6, 33.0, 54.0, 108.0]
            )(np.arange(32.0))
            e = u[k].copy()
            u[k, :32] = CubicSpline(np.arange(109.0), e)(j)
        decay = ease((5.35 - c) / 5.35)
        # Traces through the forehead, temple and helix, in millimetres.
        guides = (
            [
                [17, -5.0, -101.0],
                [19, -3.0, -98.0],
                [22, 9.0, -99.0],
                [26, 20.0, -102.0],
                [30, 26.0, -104.0],
                [32, 31.0, -103.0],
                [34, 39.0, -97.0],
                [36, 47.0, -89.0],
                [38, 54.0, -78.0],
                [40, 60.0, -70.0],
                [43, 63.0, -54.0],
                [46, 65.0, -40.0],
                [50, 68.0, -27.0],
                [53, 66.0, -24.0],
                [56, 57.0, -21.0],
                [60, 52.0, -19.0],
                [63, 58.0, -19.0],
            ]
            if side == 1
            else [
                [17, 11.0, -99.0],
                [19, 17.0, -96.0],
                [22, 27.0, -97.0],
                [26, 39.0, -93.0],
                [30, 53.0, -79.0],
                [32, 59.0, -71.0],
                [34, 66.0, -55.0],
                [36, 75.0, -34.0],
                [38, 83.0, -8.0],
                [40, 82.0, 4.0],
                [43, 78.0, 10.0],
                [46, 72.0, 13.0],
                [49, 67.0, 11.0],
                [52, 62.0, 2.0],
                [54, 58.0, -8.0],
                [57, 54.0, -16.0],
                [60, 55.0, -18.0],
                [63, 64.0, -9.0],
            ]
        )
        end = xyz(guides, np.arange(70))
        influence = ease((r - 16.0) / 2.0) * ease((63.0 - r) / 4.0)
        w = decay * influence
        u[:, :, 0] += w * (side * end[:, 0] - u[:, 0, 0])[:, None]
        u[:, :, 2] += w * (end[:, 1] - u[:, 0, 2])[:, None]
        support = (
            ease((r - 26.0) / 14.0)
            * ease((60.0 - r) / 12.0)
            * ease((c - 2.0) / 7.0)
            * ease((32.0 - c) / 20.0)
        )
        u[:, :, 2] -= (15.8 if side > 0.0 else 9.2) * support
        u[:, :, 0] -= side * 3.55 * support
        if side == -1:
            bevel = ease((r - 34.0) / 4.0) * ease((52.0 - r) / 6.0)
            u[:, :, 0] -= bevel * ease(c / 5.0) * ease((16.0 - c) / 10.0) * 4.8
            u[:, :, 2] -= bevel * ease(c / 4.0) * ease((15.0 - c) / 8.0) * 5.4
    q[:18, 0] = q[:18, -1] = 0.5 * (q[:18, 0] + q[:18, -1])
    return q


def balance(q):
    x, y, z = q.T
    a = np.abs(x + 2.0)
    r, c = np.mgrid[:70, :109].reshape(2, -1)
    col = 54.0 - abs(c - 54.0)
    # A crown which rolls over the forehead without angular corners.
    lens = (
        bell(y, 1622.0, 22.0)
        * ease((a - 14.0) / 32.0)
        * ease((107.0 - a) / 31.0)
        * ease((-z - 40.0) / 37.0)
        * ease(col / 7.0)
    )
    z -= 8.7 * lens
    z += 3.86 * bell(y, 1595.0, 12.0) * ease((-z - 78.0) / 22.0) * ease(col / 6.0)
    # Soften the broad angular change in the underlying cage. Keep both
    # the leading edge and the centre part fixed in their conformed shape.
    uv = q.reshape(70, 109, 3)
    filt = gaussian_filter(uv, (3.7, 1.56, 0), mode="nearest").reshape(-1, 3)
    weight = (
        ease((col - 2.0) / 9.0)
        * ease((r - 5.0) / 4.0)
        * ease((61.0 - r) / 9.0)
        * (0.63 * ease((16.0 - col) / 9.0) + 0.355)
    )
    q += weight[:, None] * (filt - q)
    # Round both temples and turn the blunt ends under towards the neck.
    taper = (
        ease((1536.0 - y) / 69.0)
        * ease((a - 53.0) / 38.0)
        * ease((r - 48.0) / 9.0)
        * ease((69.0 - r) / 1.92)
    )
    x -= np.sign(x) * taper * (11.8 + 2.1 * np.sin(0.37 * c))
    y += taper * (8.1 + 1.17 * np.sin(1.74 * c) + 1.3 * np.cos(0.923 * c))
    x -= (
        np.sign(x)
        * (3.5 * (r == 68) + 9.6 * (r == 69))
        * bell(col, 20.0, 5.0)
        * ease((x + 91.0) / 40.0)
    )
    y += 4.39 * ease((z - 20.0) / 54.0) * ease((r - 56.0) / 11.0)
    # Smooth, slightly irregular groupings along the growth direction.
    u = c + 1.03 * np.sin(0.104 * r + 0.103 * c)
    amp = (
        0.62 * np.sin(1.0 * u + 0.37) + 0.31 * np.sin(1.89 * u + 1.2) + 0.21 * np.cos(0.47 * u + 0.91)
    )
    f = ease((r - 6.0) / 12.0) * ease((68.0 - r) / 3.0) * ease((col - 1.0) / 7.0)
    q += unit(q - [0.0, 1574.0, 0.0]) * (f * amp)[:, None]
    # Fan across the hairline; vary the position of the part as it crosses the crown.
    rad = unit(q - [0.0, 1571.0, -11.0])
    height = np.logaddexp(0.0, (y - 1583.0) / 11.0) * 11.0
    lateral = x + 9.8 + 1.95 * np.sin(0.089 * z)
    phi = np.hypot(lateral * 0.97, height)
    warp = 0.33 * np.sin(0.18 * lateral) + 0.59 * np.sin(0.042 * z) + 0.68 * np.sin(0.094 * phi)
    flow = phi + 0.029 * lateral + 1.5 * warp
    cap = ease((r - 3.0) / 7.0) * ease((42.0 - r) / 11.0) * ease((-z + 14.0) / 51.0)
    lift = (
        1.36 * np.sin(0.32 * flow - 0.52)
        + 0.57 * np.cos(0.56 * flow + 1.9)
        + 0.53 * np.sin(0.161 * flow - 0.37)
    )
    lift *= 0.47 + 0.92 * bell(y, 1655.0, 27.0) * bell(x + 4.0, 0.0, 50.0)
    crest = ease((r - 5.0) / 8.0) * ease((37.0 - r) / 16.0) * ease((-z - 55.0) / 23.0)
    high = bell(lateral, 17.2, 10.0) + bell(lateral, -13.8, 9.1)
    lift = cap * lift * ease((col - 0.4) / 4.0) + crest * (
        3.07 * high - 2.31 * bell(lateral, 0.0, 3.4)
    )
    q += rad * lift[:, None]
    x += (
        cap
        * bell(lateral, 0.0, 18.0)
        * (1.18 * np.sin(0.142 * z + 0.32) + 0.9 * np.cos(0.22 * y + 0.29) - 1.31)
    )
    x -= 2.43 * bell(r, 21.0, 4.8) * ease((7.0 - col) / 6.0) * np.tanh(lateral / 4.0)
    y -= 3.55 * bell(r, 17.4, 5.3) * bell(lateral, 0.0, 11.4)
    # Blunt ridge at the brow, lower edge above the ears.
    y += 1.01 * bell(y, 1586.0, 9.5) * bell(x, 41.0, 22.0)
    return q


def design(P):
    q = floor(silhouette(P))
    # Restrict blending to the central rows. Preserve the pole and underside.
    R, C = np.mgrid[:70, :109]
    smooth = ease((R - 11.0) / 5.0) * ease((68 - R) / 2.8)
    average = gaussian_filter(q[:68], (0.78, 0.65, 0), mode="nearest")
    q[:68] += smooth[:68, :, None] * (average - q[:68])
    q[:18, 0] = q[:18, -1] = (q[:18, 0] + q[:18, -1]) * 0.5
    target = roots(comb(parting(inside(q), P)))
    from portrait.condition import constrain

    T = grid(np.zeros((2 * 69 * 108, 3)), 108)
    remap = np.arange(P.shape[0] * P.shape[1])
    remap[108 : 109 * 18 : 109] -= 108
    q = target.reshape(-1, 3).copy()
    constrain(P.reshape(-1, 3), remap[T], q, min_area=0.012, min_cos=0.012)
    q = rows(q[remap].reshape(P.shape)).reshape(-1, 3)
    optimise(P.reshape(-1, 3), T, q)
    q = balance(q)
    q[remap] = q
    constrain(P.reshape(-1, 3), remap[T], q, min_area=0.0095, min_cos=0.011)
    return q[remap].reshape(P.shape)


def settle(v, t, q, h, f):
    u = q.reshape(-1, 109, 3)
    val = np.zeros_like(u)
    for s in [1, -1]:
        p = u[:, ::s]
        r, c = np.mgrid[:70, :109]
        edge = p[:, 0]
        target, n = closest(h, f, edge)
        gap = np.linalg.norm(edge - target, axis=1)[:, None]
        w = ease((r - 15.0) / 3.9) * ease((59.0 - r) / 6.0)
        d = (
            0.265
            + (0.42 if s > 0 else 0.79) * bell(r[:, 0], 40.0, 5.9)
            + 0.68 * bell(r[:, 0], 52.0, 6.0)
        )
        offset = (target - edge) * np.maximum(0.0, 1.0 - d[:, None] / gap.clip(0.3))
        offset = 0.27 * gaussian_filter1d(offset, 0.68, axis=0) + 0.73 * offset
        shift = w * ease((4.9 - c) / 5.3)
        if s < 0:
            shift *= 1.0 - 0.998 * ease((r - 37.0) / 2.3) * ease((48.0 - r) / 3.1) * ease(
                (c + 0.51) / 1.71
            )
        val[:, ::s] += shift[:, :, None] * offset[:, None, :]
    val[:18, 0] = val[:18, -1] = 0.5 * (val[:18, 0] + val[:18, -1])
    u += val
    z = 54.0 - np.abs(c - 54.0)
    pinch = bell(r, 63.1, 2.48) * ease((13.0 - z) / 10.0)
    u[:, :, 0] -= np.sign(u[:, :, 0]) * pinch * 4.95
    u[:, :, 2] += 1.86 * pinch
    remap = np.arange(q.shape[0])
    remap[108 : 109 * 18 : 109] -= 108
    constrain(v, remap[t], q, min_area=0.008, min_cos=0.009)
    q[:] = q[remap]
