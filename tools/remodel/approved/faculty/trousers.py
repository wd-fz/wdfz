"""Full-length trousers, articulated shoe soles and tied laces."""

import numpy as np
from meshutil import adjacency
from pupils.shape import avg, bell, ease, gentle, improve, normal, unit
from pupils.zipper import sample
from scipy.interpolate import PchipInterpolator
from scipy.sparse.csgraph import connected_components

from .topology import loops, order


def tube(v, t, step):
    # Follow each complete row by vertex adjacency. A spatial sort would swap
    # the two flanks at the fold on the inner left calf.
    A = adjacency(t, len(v)).tocsr()
    theta = np.zeros(len(v))
    for side in (-1, 1):
        for i in range(39):
            idx = np.flatnonzero((step == i) & (v[:, 0] * side > 0.0))
            row = [idx[0]]
            for _ in range(1, len(idx)):
                options = A[row[-1]].indices
                pick = next(j for j in options if step[j] == i and j not in row[-2:])
                row.append(pick)
            if len(set(row)) != len(idx):
                raise ValueError("trouser ring")
            xyz = v[row]
            x, z = xyz[:, 0], xyz[:, 2]
            polar = (x - np.mean(x)) / np.ptp(x) + 1j * (z - np.mean(z)) / np.ptp(z)
            if np.imag(np.vdot(polar, np.roll(polar, -1))) < 0.0:
                polar = polar[::-1]
                row = row[::-1]
            unit = np.exp(np.arange(len(idx)) * (2j * np.pi / len(idx)))
            aim = unit * np.vdot(unit, polar)
            theta[row] = np.angle(aim) + 0.23 * np.angle(polar / aim)
    return theta


def crease(v, t):
    edges = [a for a in loops(t) if len(a) < 50]
    step = order(v, t, np.hstack(edges))
    phi = tube(v, t, step)
    c = np.cos(phi)
    s = np.sin(phi)
    side = np.sign(v[:, 0])
    y = PchipInterpolator(
        [
            0.0,
            1.0,
            2.0,
            3.0,
            4.0,
            6.0,
            9.0,
            12.0,
            15.0,
            18.0,
            21.0,
            24.0,
            27.0,
            30.0,
            33.0,
            36.0,
            39.0,
        ],
        [
            79.0,
            80.6,
            84.0,
            91.0,
            101.0,
            125.0,
            171.0,
            222.0,
            280.0,
            336.0,
            386.0,
            431.0,
            468.0,
            508.0,
            555.0,
            611.0,
            673.0,
        ],
    )(np.minimum(step, 39))
    mark = np.array(
        [
            79.0,
            90.0,
            106.0,
            127.0,
            153.0,
            182.0,
            216.0,
            300.0,
            360.0,
            421.0,
            465.0,
            527.0,
            586.0,
            675.0,
        ]
    )

    def interp(values):
        return PchipInterpolator(mark, values)(y)

    xmid = interp(
        [81.8, 81.8, 82.0, 82.0, 83.0, 85.0, 86.0, 91.0, 91.0, 89.0, 86.0, 85.0, 84.0, 83.0]
    )
    zmid = interp(
        [-11.0, -10.0, -9.0, -3.0, 2.0, 7.0, 7.0, 7.0, 5.0, -2.0, -7.0, -18.0, -25.0, -33.0]
    )
    rx = interp(
        [53.0, 55.0, 55.0, 57.0, 62.0, 61.0, 60.0, 60.0, 59.0, 59.0, 59.0, 62.0, 70.0, 77.0]
    )
    rz = interp(
        [87.5, 89.0, 88.0, 80.0, 71.0, 70.0, 72.0, 76.0, 78.0, 82.0, 85.0, 89.0, 90.0, 94.0]
    )
    front = ease((-s - 0.25) / 0.75)
    hem = ease((177.0 - y) / 68.0)
    # Slightly straighter inseams with a light fold over the instep.
    hang = 1.45 * np.sin(3.0 * phi + 0.3 * side + 0.022 * y) + 1.18 * np.cos(5.0 * phi - 0.016 * y)
    broad = 1.55 * np.sin(0.035 * y + phi * 4.1 + 0.81 * side)
    wave = 2.1 * np.cos(0.113 * y + 2.0 * c + side) * hem
    crease = bell(c, 0.07 * side, 0.155) * ease((y - 87.0) / 95.0)
    delta = hang + broad + wave + crease * 3.5
    x = xmid * side + (rx + delta) * c
    z = zmid + (rz + delta) * s
    x -= side * 11.8 * hem * ease((0.35 - side * c) / 0.91) * ease((s + 0.19) / 0.61)
    z += 3.7 * hem * ease((s + 0.05) / 0.82)
    h = y + (v[:, 1] - y) * 0.38 * ease((y - 144.0) / 93.0)
    h += hem * (1.4 * side + 15.8 * front - 3.1 * s + 2.1 * np.sin(2.0 * phi + 0.82 * side))
    q = np.c_[x, h, z]
    blend = 0.17 * ease((step - 3.0) / 4.0) + 0.83 * ease((step - 31.0) / 8.0)
    q += blend[:, None] * (v - q)
    gentle(t, q, 0.45 * bell(step, 37.0, 3.2), 2)
    return q


def inseam(q, t):
    a, b = sorted([i for i in loops(t) if len(i) < 50], key=lambda i: q[i, 0].mean())
    bias = order(q, t, a) - order(q, t, b)
    x, y, z = q.T
    inner = bell(x, 0.0, 39.0) * ease((y - 645.0) / 66.0) * ease((902.0 - y) / 57.0)
    q[:, 0] += 7.9 * np.tanh(bias / 6.4) * inner
    gentle(t, q, 0.49 * inner, 5)
    return q


def tuck(q):
    x, y, z = q.T
    lap = ease((y - 801.0) / 112.0)
    q[:, 0] *= 1.0 - 0.078 * lap
    q[:, 0] -= 8.1 * ease((x - 94.0) / 52.0) * ease((y - 849.0) / 61.0)
    q[:, 2] -= (z + 44.0) * lap * 0.087
    q[:, 2] += 6.5 * lap * bell(y, 923.0, 49.0) * bell(x, 11.0, 46.0) * ease((-z - 89.0) / 39.0)
    return q


def welt(v, t):
    n = normal(v, t)
    base = t[(n[:, 1] < -0.80) & (v[t, 1].max(1) < 28.0)]
    count, g = connected_components(adjacency(base, len(v)))
    group = np.bincount(g)[g]
    heel = group == 36
    pad = group == 108
    if heel.sum() != 72 or pad.sum() != 216:
        raise ValueError("shoe sole")
    x, y, z = v.T
    iron = heel | pad
    rise = 11.96 * ease((-z - 135.0) / 71.0) + 11.9 * ease((z + 78.0) / 61.0)
    want = np.where(heel, 0.0, rise)
    lift = np.zeros(len(v))
    A = avg(t, len(v))
    loose = 0.92 * ease((58.0 - y) / 27.0)
    for _ in range(52):
        lift = loose * (A @ lift)
        lift[iron] = want[iron] - y[iron]
    q = v.copy()
    q[:, 1] += lift
    return q


def bar(v, t, shoe, f):
    d = unit(np.array([0.0, -0.81, 0.57]))
    span = np.array([1.0, 0.0, 0.0])
    basis = np.stack([span, np.cross(d, span), d], axis=1)
    base = shoe @ basis
    original = v @ basis
    feet = f[np.any((shoe[f, 2] < -37.0) & (shoe[f, 1] > 49.0), axis=1)]
    depth, tri, w = sample(base, feet, original[:, :2])
    if not np.isfinite(depth).all():
        raise ValueError("lace off shoe")
    mat = avg(t, len(v))
    need = 0.45 + original[:, 2] - depth
    offset = need.copy()
    for _ in range(12):
        offset = np.maximum(need, mat @ offset - 0.052)
    q = original.copy()
    q[:, 2] -= offset
    return improve(v, t, q @ basis.T, 0.46)
