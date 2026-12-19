"""R03's watch, in a tapered frame fixed to the forearm.

The two old 28-sided end caps went through the wrist like solid discs.
Spend their 52 triangles on the case back and bevels instead. Keep the
28 samples across both strap edges, all 341 vertices and 392 triangles.
Dimensions are in millimetres in a local frame at the original bracelet.
"""

import numpy as np

from finish_mesh import unit


def bezel(q, N, paint, t, shift=0.50):
    out = np.array([0.92426, 0.0, -0.38176])
    out = unit(out)
    up = np.array([0.0, 1.0, 0.0])
    side = np.cross(out, up)
    center = np.array([-9.58, 11.0, -2.05]) + out * (24.15 + shift)
    # The 52 triangles used to close the strap across the arm go to
    # the rounded edge and back of the 31 mm case, still 244 in all.
    k = 56

    def ring(count, r, h, axial, rim, tone):
        nonlocal k
        rads = np.arange(count) * 2.0 * np.pi / count
        radial = -np.cos(rads)[:, None] * up - np.sin(rads)[:, None] * side
        I = np.arange(k, k + count)
        k += count
        q[I] = center + radial * r + out * h
        N[I] = unit(axial * out + rim * radial)
        paint[I, :3] = tone
        return I

    metal = [0.079, 0.086, 0.092]
    edge = [0.16, 0.17, 0.19]
    rubber = [0.026, 0.032, 0.038]
    back = ring(26, 14.16, 0.0, -1.0, 0.0, rubber)
    a = ring(26, 14.16, 0.0, -0.58, 0.8, metal)
    b = ring(27, 15.22, 0.84, -0.18, 1.0, metal)
    c = ring(27, 15.22, 4.37, 0.27, 0.92, [0.05, 0.056, 0.06])
    d = ring(27, 14.38, 5.42, 0.86, 0.5, edge)
    lip = ring(27, 14.38, 5.42, 1.0, 0.0, [0.042, 0.048, 0.05])
    dial = ring(32, 12.63, 5.42, 1.0, 0.0, [0.062, 0.066, 0.071])
    fs = [(back[0], back[j + 1], back[j]) for j in range(1, len(back) - 1)]

    def bridge(L, R):
        i = j = 0
        while i < len(L) or j < len(R):
            l, r = L[i % len(L)], R[j % len(R)]
            if (i + 1) * len(R) <= (j + 1) * len(L):
                i += 1
                fs.append((l, L[i % len(L)], r))
            else:
                j += 1
                fs.append((l, R[j % len(R)], r))

    for pair in [(a, b), (b, c), (c, d), (lip, dial)]:
        bridge(*pair)
    if k != 248 or len(fs) != 244:
        raise ValueError("R03 case budget")
    t[56:300] = fs
    off = q[248:].copy() - q[248]
    q[248:] = off + center + 5.42 * out
    q[249:281] = q[dial]
    paint[248:281, :3] = [0.012, 0.019, 0.025]
    paint[281:321, :3] = [0.46, 0.47, 0.427]
    paint[321:, :3] = [0.73, 0.76, 0.66]


def axes(a):
    part = a.by_name("CampusCloth")
    watch = part["POSITION"].astype(float) * 1000.0
    p = watch[:56].reshape(2, 28, 3)
    mid = p.mean((0, 1))
    N = p[1].mean(0) - p[0].mean(0)
    N /= np.linalg.norm(N)
    X = p[0, 0] - p[0, 14]
    X /= np.linalg.norm(X)
    Z = np.cross(X, N)
    return mid, np.array([X, N, Z]).T


def fit(a):
    mid, ax = axes(a)
    if np.max(abs(ax.T @ ax - np.eye(3))) > 1e-4:
        raise ValueError("R03 distorted watch frame")
    p = a.by_name("CampusCloth")
    if len(p["POSITION"]) != 341 or len(p["indices"]) != 392 or not np.all(p["JOINTS_0"][:, 0] == 16):
        raise ValueError("R03 unexpected watch geometry")
    q = (p["POSITION"].astype(float) * 1e3 - mid) @ ax
    b = q[:56]
    # reduce offset from the forearm axes and follow its taper
    y = b[:, 1] + 11.0
    r = np.arctan2(b[:, 2] / 22.58, b[:, 0] / 30.47)

    x = -8.43 - 0.106 * y
    z = -2.41 + 0.026 * y
    rx = 24.53 + 0.092 * y
    rz = 20.87 + 0.11 * y
    nx = rx * np.cos(r) + 0.91 * np.sin(r)
    nz = rz * np.sin(r) + 0.36 * np.cos(r)
    norm = unit(np.stack([np.cos(r) / rx, np.zeros_like(r), np.sin(r) / rz], axis=1))
    norm[:, 1] = 0.106 * norm[:, 0] - 0.026 * norm[:, 2] - 0.079
    p["NORMAL"][:56] = unit(norm) @ ax.T
    b[:] = np.stack([x + nx, y, z + nz], axis=1)

    N = p["NORMAL"].astype(float) @ ax
    bezel(q, N, p["COLOR_0"], p["indices"])
    p["NORMAL"][56:248] = N[56:248] @ ax.T
    p["POSITION"][:] = (mid + q @ ax.T) * 0.001
