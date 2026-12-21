"""Build a shared neck seam, fold the collar and set the headphone bridge on the shoulders."""

import numpy as np
from finish_mesh import bell, ease, unit
from meshutil import adjacency, vertex_normals
from portrait.crew import boundaries
from scipy.optimize import linear_sum_assignment

from .xu_mesh import grids, pieces


def put(p, r, b, v, t, q, mask=None, amt=0.0):
    def area(v):
        a, b, c = v[t].transpose(1, 0, 2)
        return np.cross(b - a, c - a)

    a = area(v)
    u = area(q)
    cos = (unit(a) * unit(u)).sum(1)
    bad = cos <= 0.0
    if bad.any():
        raise ValueError("R04 surface inverted during tailoring")
    n = vertex_normals(q, t)
    if amt:
        A = adjacency(t, len(v))
        n = unit(n + amt * (A @ n / A.sum(1).A - n))
    if p["material"] == "Skin":
        x, y, z = q.T
        a = abs(x + 2.0)
        radial = unit(np.c_[x + 2.0, 0.75 - 0.37 * (y - 1421.0), z - 0.45])
        k = ease((1464.0 - y) / 24.0) * ease((-z + 18.0) / 47.0)
        n = unit(n + (0.86 * k)[:, None] * (radial - n))
    back = b
    if mask is not None:
        r = r.copy()
        r[r] = mask[b]
        back = b[mask[b]]
    p["POSITION"][r] = q[back] * 0.001
    p["NORMAL"][r] = n[back]
    if "TANGENT" in p:
        tan = p["TANGENT"][r, :3]
        p["TANGENT"][r, :3] = unit(tan - n[back] * (tan * n[back]).sum(-1, keepdims=True))


def linked(a, b):
    def phase(p):
        return np.arctan2(p[:, 0], -p[:, 2] - 8.0)

    d = np.abs(np.exp(1j * phase(a))[:, None] - np.exp(1j * phase(b)))
    i, j = linear_sum_assignment(d * d)
    if (np.diff(np.r_[j, j[0]]) % len(b)).sum() != len(b):
        raise ValueError("R04 neckline winding")
    v = b.copy()
    for k, (l, r) in enumerate(zip(j, np.roll(j, -1))):
        ids = np.arange(l, l + (r - l) % len(b) + 1) % len(b)
        dx = np.linalg.norm(np.diff(b[ids], axis=0), axis=1).cumsum()
        v[ids[0]] = a[k]
        if len(ids) > 2:
            v[ids[1:-1]] = a[k] + (a[(k + 1) % len(a)] - a[k]) * (dx[:-1] / dx[-1])[:, None]
    return v


def join(a):
    for n, p, r, b, v, t, w in pieces(a):
        if n == "head":
            break
    rim = boundaries(t)
    rim = rim[v[rim, 1] < 1390.0]
    order = np.argsort(np.arctan2(v[rim, 0], -v[rim, 2] - 8.0))
    idx = rim[order]
    phi = np.arange(32) * np.pi / 16
    co = np.cos(phi)
    si = np.sin(phi)
    f = np.maximum(0.0, co) ** 2.1
    edge = np.stack((-2.0 + 48.5 * si, 1421.5 - 20.0 * f, -1.0 - 49.0 * co), -1)
    target = v.copy()
    x, y, z = v.T
    rate = ease((1466.0 - y) / 23.0)
    radius = np.hypot(x + 2.0, z)
    k = 1.0 - rate * ease((radius - 40.0) / 17.0) * (1.0 - 48.2 / radius.clip(0.1))
    target[:, 0] = -2.0 + (x + 2.0) * k
    target[:, 2] = z * k
    # Remove the shallow groove left by the old neck trim.
    front = (
        ease((-z - 22.0) / 16.0)
        * ease((1450.0 - y) / 14.0)
        * ease((35.0 - abs(x + 2.0)) / 13.0)
        * ease((y - 1403.0) / 20.0)
    )
    arc = -44.7 - 0.148 * (y - 1431.0) - 0.0059 * (y - 1431.0) ** 2 + 0.0091 * (x + 1.1) ** 2
    target[:, 2] += np.clip(arc - z, -5.2, 8.1) * 0.94 * front
    target[idx] = linked(edge, v[idx])
    put(p, r, b, v, t, target, (y < 1466.0), 0.37)
    for n, p, r, b, v, t, w, I, P in grids(a):
        if n == "pullover":
            g = np.empty_like(P[0])
            g[::2] = edge
            g[1::2] = 0.5 * (edge + np.roll(edge, -1, 0))
            Q = P.copy()
            diff = g - P[0]
            h = np.arange(len(P))[:, None]
            Q[:, :, 1] += diff[:, 1] * ease((12.0 - h) / 11.7)
            Q[:, :, 0] += diff[:, 0] * ease((7.0 - h) / 6.8)
            Q[:, :, 2] += diff[:, 2] * ease((8.0 - h) / 7.7)
            Q[0] = g
            q = v.copy()
            q[I] = Q
            shirt = q, t
            put(p, r, b, v, t, q)
        if n == "collar":
            c = np.linspace(0.16, np.pi * 2 - 0.16, 64)
            X = np.sin(c)
            Z = np.cos(c)
            front = np.maximum(0.0, Z) ** 2.08
            Q = P.copy()
            for j, (rad, height, drop) in enumerate(
                [
                    (50.0, 1427.0, 22.0),
                    (51.5, 1444.0, 19.8),
                    (53.0, 1450.0, 26.4),
                    (55.0, 1452.0, 28.4),
                    (58.0, 1447.0, 28.0),
                    (62.0, 1433.0, 28.0),
                    (62.6, 1430.0, 30.0),
                    (61.0, 1431.0, 30.0),
                ]
            ):
                Q[j, :, 0] = -2.0 + rad * X
                Q[j, :, 1] = (
                    height
                    - drop * front
                    - 2.1 * front**3.2
                    - 2.7 * np.maximum(-Z, 0.0)
                    - 10.4 * bell(Z, 0.37, 0.31) * bell(j, 2.9, 2.4)
                )
                Q[j, :, 2] = -1.0 - (rad + 1.0) * Z - 5.0 * front
            c_end = np.minimum(np.arange(64), np.arange(64)[::-1])
            side = np.tanh(X * 36.0)
            amount = ease((6.0 - c_end) / 5.0)
            Q[:, :, 0] += (
                side * amount * np.array([-0.7, 3.7, 6.6, 6.9, 3.2, -3.8, -9.2, -9.1])[:, None]
            )
            Q[:, :, 1] += amount * np.array([-0.2, -4.1, -3.6, -3.3, -2.8, -1.26, 0.0, 0.0])[:, None]
            Q[:, :, 2] += amount * np.array([-0.3, -0.4, 1.0, 1.3, -0.8, -1.7, -2.0, -3.0])[:, None]
            setfold(*shirt, Q)
            q = v.copy()
            q[I] = Q
            put(p, r, b, v, t, q)


def audio(a):
    from scipy.spatial.transform import Rotation

    for n, p, r, b, v, t, w, I, P in grids(a):
        if n.startswith("can"):
            sign = 1 if n == "canR" else -1
            center = P[17].mean(0)
            axis = unit(P[-1].mean(0) - P[0].mean(0))
            off = P - center
            depth = off @ axis
            side = off - depth[:, :, None] * axis
            theta = np.arange(48) * np.pi / 24.0
            off += (
                unit(side)
                * (0.62 * bell(np.arange(30), 5.0, 1.8)[:, None] * np.cos(19.0 * theta - 0.83))[
                    :, :, None
                ]
            )
            shrink = 0.19 * ease((-depth - 5.0) / 17.0)
            off -= ((depth + 5.0) * shrink)[:, :, None] * axis
            rotated = Rotation.from_rotvec([-0.06, sign * 0.156, sign * 0.064])
            goal = np.array([sign * 49.0 - 2.65, 1399.0, -109.04 + 0.51 * sign])
            Q = goal + off @ rotated.as_matrix().T
            q = v.copy()
            q[I] = Q
            put(p, r, b, v, t, q)
        if n == "loop":
            np.arange(len(P))
            x, y, z = P.mean(1).T
            front = ease((22.0 - z) / 108.0)
            side = ease((64.0 - z) / 55.0)
            lateral = np.tanh((x + 2.0) / 21.0)
            indent = ease((-z - 60.0) / 10.0)
            curve = np.column_stack(
                (
                    x + 3.0 * lateral * side + 3.02 * lateral * front - 0.65,
                    y - 2.35 - 5.6 * side + 13.1 * front,
                    z - 30.81 * front - 1.32 * ease((z + 2.0) / 55.0),
                )
            )
            shoulder = ease((z + 61.0) / 60.0) * ease((42.0 - z) / 61.0)
            curve[:, 1] -= 3.5 * shoulder
            r0 = unit(np.gradient(P.mean(1), axis=0))
            r1 = unit(np.gradient(curve, axis=0))
            side0 = unit(np.cross(r0, [0.0, 1.0, 0.0]))
            side1 = unit(np.cross(r1, [0.0, 1.0, 0.0]))
            up0 = unit(np.cross(side0, r0))
            up1 = unit(np.cross(side1, r1))
            off = P - P.mean(1)[:, None, :]
            d = (off * side0[:, None, :]).sum(-1)
            h = (off * up0[:, None, :]).sum(-1)
            size = 1.0 - 0.29 * indent + 0.085 * ease((z + 7.0) / 49.0)
            cushion = 0.09 + 0.29 * ease((z + 70.0) / 85.0) - 0.18 * indent
            Q = (
                curve[:, None, :]
                + (d * (1.0 + cushion[:, None]))[:, :, None] * side1[:, None, :]
                + (h * size[:, None])[:, :, None] * up1[:, None, :]
            )
            for side, bend in [(1, 0.675), (-1, -0.436)]:
                joint = Q[::side][:8]
                s = ease(1.0 - np.arange(8.0) / 7.0)
                joint[:, :, 0] -= side * bend * s[:, None]
            q = v.copy()
            q[I] = Q
            put(p, r, b, v, t, q)


def height(P, T, X):
    a, b, c = P[T].transpose(1, 0, 2)
    ax, ay, az = a.T
    ux, uy, uz = (b - a).T
    vx, vy, vz = (c - a).T
    den = ux * vz - uz * vx
    scan = []
    for x, y, z in X.reshape(-1, 3):
        u = ((x - ax) * vz - (z - az) * vx) / den
        w = ((z - az) * ux - (x - ax) * uz) / den
        use = (u >= 0.0) & (w >= 0.0) & (u + w <= 1.0)
        scan.append((ay + u * uy + w * vy)[use].max(initial=-1e4))
    return np.array(scan).reshape(X.shape[:-1])


def setfold(P, T, Q):
    surf = height(P, T, Q[5:])

    edge = np.maximum(surf[1], surf[2])
    Q[6, :, 1] = np.where(edge > 0.0, 0.68 + edge, Q[6, :, 1])
    Q[7, :, 1] = Q[6, :, 1] + 1.43
    Q[5, :, 1] = Q[6, :, 1] + 3.1
    Q[4, :, 1] += 0.38 * (Q[5, :, 1] - Q[4, :, 1] + 9.0)


def shape(a):
    for n, p, r, b, v, t, w, I, P in grids(a):
        q = v.copy()
        x, y, z = v.T
        s = np.sign(x)
        if n == "pullover":
            q[:, 0] -= (
                s
                * ease((abs(x) - 85.0) / 35.0)
                * ease((1304.0 - y) / 77.0)
                * ease((y - 1053.0) / 36.0)
                * 4.4
            )
        elif n.startswith("sleeve"):
            side = ease((195.0 - abs(x)) / 58.0)
            q[:, 0] += (
                s * (0.15 + 0.85 * side) * ease((1286.0 - y) / 70.0) * ease((y - 995.0) / 94.0) * 13.2
            )
            # Bury the open top edge below the ribbed band.
            q[I[:5], 0] -= s[I[:5]] * np.array([5.5, 4.7, 3.24, 1.7, 0.39])[:, None]
            q[I[:5], 1] -= np.array([4.5, 4.17, 3.1, 1.45, 0.54])[:, None]
        else:
            continue
        put(p, r, b, v, t, q, mask=np.any(abs(q - v) > 0.0, 1))


def curve(a):
    for n, p, r, b, v, t, w, I, P in grids(a):
        if n != "loop":
            continue
        x, y, z = P.mean(1).T
        lat = np.tanh((x + 2.0) / 26.0)
        narrow = ease((z + 96.0) / 73.0) * ease((49.0 - z) / 62.0)
        setdown = ease((z + 98.0) / 72.0) * ease((43.0 - z) / 59.0)
        q = v.copy()
        Q = P.copy()
        Q[:, :, 0] -= (lat * narrow * 9.7)[:, None]
        Q[:, :, 1] -= (6.1 * setdown)[:, None]
        q[I] = Q
        put(p, r, b, v, t, q)
