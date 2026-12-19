"""Transfer wrist motion through the cuffs and relax each sleeve cap.

The sports jersey ends above the elbow. Only the exposed arm needs
adjustment there. Both uniform jackets share a cut, with different hems.
"""

import numpy as np
from clearance import Rig
from finish_mesh import bell, ease
from meshutil import adjacency, vertex_normals, weld
from portrait.condition import constrain
from portrait.sportswear import surface
from portrait.xu_action import bind
from scipy.sparse.csgraph import connected_components


def pieces(p, B):
    v, t, b = weld(p["POSITION"].astype(float) * 1e3, p["indices"], 0.001)
    _, g = connected_components(adjacency(t, len(v)))
    for i, cnt in enumerate(np.bincount(g)):
        if cnt not in [1689, 2049, 4910]:
            continue
        m = g == i
        r = m[b]
        tri = (np.cumsum(m) - 1)[t[m[t].all(1)]]
        back = (np.cumsum(m) - 1)[b[r]]
        w = np.zeros((cnt, len(B)))
        w[back] = (np.eye(len(B))[p["JOINTS_0"][r]] * p["WEIGHTS_0"][r, :, None]).sum(1)
        yield v[m], tri, r, back, w


def cuff(y):
    return ease((71.0 - y) / 80.0)


def join(s):
    t = np.clip(0.5 - s / 202.0, 0.0, 1.0)
    return 0.84 * t + 0.16 * ease(t)


def sleeves(v, t, w, B, role):
    x, y, z = v.T
    q = v.copy()
    A = adjacency(t, len(v))
    cutoff = 1259 if role == "lin" else 1248
    low = y < cutoff
    n, g = connected_components(A[low][:, low])
    links = sorted(
        [np.flatnonzero(low)[g == j] for j in range(n) if (g == j).sum() > 95],
        key=lambda i: x[i].mean(),
    )
    if len(links) != 3:
        raise ValueError("sleeves")
    norm = A.sum(1).A1
    for idx, j, s in [(links[0], 15, -1.0), (links[2], 6, 1.0)]:
        limb = np.zeros(len(v))
        limb[idx] = 1.0
        for _ in range(15):
            limb += 0.72 * (A @ limb / norm - limb)
            limb[low] = 0.0
            limb[idx] = 1.0
        X = s * x
        distance = y - B[j + 1, 1, 3] * 1e3
        wrist = y - B[j + 2, 1, 3] * 1e3
        armpit = ease((1320.0 - y) / 57.0)
        # Outer and inner seam allowance at the wrist
        curve = 7.6 * ease((65.0 - wrist) / 69.0)
        q[:, 1] += limb * curve
        q[:, 0] += s * limb * (0.075 * (X - 196.0) + 2.0) * ease((61.0 - wrist) / 57.0)
        q[:, 2] += limb * (0.057 * (z + 26.0) + 1.6) * ease((61.0 - wrist) / 57.0)
        # fit each sleeve across the inside of the elbow
        delta = (18.0 + 19.0 * ease((distance + 70.0) / 192.0)) * ease((wrist - 2.0) / 75.0)
        shift = (limb * delta - 1.9 * ease((X - 85.0) / 40.0)) * ease((X - 65.0) / 49.0) * armpit
        q[:, 0] += s * shift * (0.17 + 0.83 * ease((239.0 - X) / 68.0))
        q[:, 2] += (7.2 * bell(distance, 4.0, 94.0) * limb) * ease((-z - 13.0) / 36.0)
        # Follow the forearm across the crook, then the cuff around the wrist.
        hand = cuff(wrist + curve)
        elbow = join(distance)
        sel = idx[distance[idx] < 118.0]
        w[sel] = 0.0
        w[sel, j + 2] = hand[sel]
        w[sel, j + 1] = (1.0 - hand[sel]) * elbow[sel]
        w[sel, j] = (1.0 - hand[sel]) * (1.0 - elbow[sel])
    # Relax the armpit where the inner sleeve doubles back on itself.
    inner = ease((abs(x) - 76.0) / 39.0) * ease((201.0 - abs(x)) / 48.0)
    mid = ease((y - 1170.0) / 75.0) * ease((1376.0 - y) / 66.0)
    region = inner * mid * ease((105.0 - abs(z)) / 51.0)
    for _ in range(44):
        q += 0.63 * region[:, None] * (A @ q / norm[:, None] - q)
    # The shoulder is one fabric piece. Feather the rotation through the sleeve cap.
    f = ease((y - 1120.0) / 91.0) * ease((1407.0 - y) / 60.0) * ease((abs(x) - 74.0) / 27.0)
    for _ in range(39):
        w += 0.71 * f[:, None] * (A @ w / norm[:, None] - w)
    hem = links[1]
    keep = ease((1034.0 - y[hem]) / 62.0) * 0.95
    w[hem, 0] += keep * (w[hem, 10] + w[hem, 19])
    for i in [10, 19]:
        w[hem, i] *= 1.0 - keep
    w[:] = np.maximum(w, 0.0)
    ids = np.argsort(-w, axis=1, kind="stable")[:, 4:]
    np.put_along_axis(w, ids, 0.0, axis=1)
    w /= w.sum(1, keepdims=True)
    focus = bell(y, 1107.0, 60.0) * ease((abs(x) - 183.0) / 42.0) * ease((-z - 15.0) / 30.0)
    for _ in range(4):
        q += 0.34 * focus[:, None] * (A @ q / norm[:, None] - q)
    return q


def wrist(v, t, w, B):
    sign = 1.0 if v[:, 0].mean() > 0 else -1.0
    k = 8 if sign > 0.0 else 17
    d = v - B[k, :3, 3] * 1.0e3
    y = d[:, 1]
    q = v.copy()
    amount = ease((y + 49.0) / 43.0)
    q[:, 0] -= 0.163 * d[:, 0] * amount
    q[:, 2] -= 0.19 * d[:, 2] * amount
    sel = y > -60.0
    z = cuff(y)
    w[sel] = 0.0
    w[sel, k] = z[sel]
    w[sel, k - 1] = 1.0 - z[sel]
    constrain(v, t, q, min_cos=0.32, min_area=0.3, verbose=False)
    return q


def qelbow(v, t, w, B):
    j = 7 if v[:, 0].mean() > 0.0 else 16
    u = v - B[j, :3, 3] * 1.0e3
    y = u[:, 1]
    amount = (0.092 * bell(y, 0, 41.0) + 0.046 * bell(y, 31, 72.0)) * ease((y + 142.0) / 58.0)
    q = v.copy()
    q[:, 2] += amount * (2.0 - u[:, 2])
    q[:, 0] += 0.63 * amount * (2.0 - u[:, 0])
    z = join(y * 1.225)
    # Leave original sleeve anchor intact above the crook.
    near = ease((100.0 - abs(y)) / 39.0)
    flex = np.zeros_like(w)
    flex[:, j] = z
    flex[:, j - 1] = 1.0 - z
    w += (flex - w) * near[:, None]
    edge = ease((v[:, 1] - 1162.0) / 48.0) * (j == 16)
    q[:, 0] += edge * 0.035 * (-176.0 - v[:, 0])
    q[:, 2] += edge * 0.077 * (-39.0 - v[:, 2])
    d = v[:, 1] - B[j + 1, 1, 3] * 1.0e3
    near = (d > -60.0) & (d < 88.0)
    follow = ease((40.0 - d[near]) / 83.0)
    w[near, j + 1] = follow
    w[near, j] = 1.0 - follow
    w[near, j + 2] = 0.0
    return q


def hands(a, role):
    B = np.linalg.inv(Rig(a.g).ibm)
    p = a.by_name("Skin")
    for v, t, r, b, w in pieces(p, B):
        if role == "qiao":
            q = qelbow(v, t, w, B)
        else:
            q = wrist(v, t, w, B)
        bind(p, r, b, w)
        p["POSITION"][r] = q[b] * 0.001
        surface(p, r, vertex_normals(q, t)[b], ease(np.linalg.norm(q - v, axis=1)[b] / 1.0))


def jacket(a, role, *, fit=sleeves):
    B = np.linalg.inv(Rig(a.g).ibm)
    from .waist import cutline

    p = a.by_name(cutline(role))
    v, t, r, b, w = next(pieces(p, B))
    q = fit(v, t, w, B, role)
    bind(p, r, b, w)
    p["POSITION"][r] = q[b] * 0.001
    surface(p, r, vertex_normals(q, t)[b], ease(np.linalg.norm(q - v, axis=1)[b] / 1.3))


def sports_arm(v, faces):
    x, y, z = v.T
    right = x.mean() < 0.0
    q = v.copy()
    # Follow the radial bulge down to the smaller wrist. Bias towards
    # the exposed outside of the arm, preserving clearance at the sleeve rim.
    t = ease((1124.0 - y) / 155.0)
    axis = -(169.0 + 21.0 * t) if right else 175.0 + 22.0 * t
    core = (-36.0 - 9.0 * t) if right else (-15.0 - 26.0 * t)
    peak = ease((1162.0 - y) / 59.0) * ease((y - 957.0) / 72.0)
    amt = (0.074 if right else 0.167) * peak
    q[:, 0] += amt * (x - axis) + (-0.6 if right else 1.4) * peak
    q[:, 2] += 0.061 * peak * (z - core)
    q[:, 2] += 1.86 * bell(y, 1097.0, 32.0) * ease((z - core - 10.0) / 17.0)
    inner = ease((169.0 - x) / 23.0) * bell(y, 1034.0, 76.0) if not right else 0.0
    if not right:
        q -= inner[:, None] * (q - v)
        q[:, 0] += 1.88 * inner
    # Smooth the flat-sided section just above the elbow without filling
    # the crook or changing the sleeve and wrist boundaries.
    u, h, d = q.T
    hot = ease((h - 984.0) / 56.0) * ease((1190.0 - h) / 47.0)
    side = -1.0 if right else 1.0
    slide = ease((1089.0 - h) / 130.0)
    root = ease((h - 1082.0) / 84.0)
    axis = 168.0 + 4.0 * root + 20.0 * slide if right else 175.0 + 3.0 * root + 22.0 * slide
    center = -35.0 - 6.0 * slide if right else -16.0 + 5.0 * root - 28.0 * slide
    depth = 33.0 - 2.0 * root + 1.0 * slide
    width = 32.0 - 3.0 * root + 1.0 * slide if right else 33.0 - 7.0 * root + 1.0 * slide
    rho = np.sqrt(((side * u - axis) / width) ** 2 + ((d - center) / depth) ** 2)
    mix = 0.62 * hot
    delta = mix * (1.0 / np.maximum(0.46, rho) - 1.0)
    area = delta[:, None] * np.column_stack([u - side * axis, np.zeros_like(h), d - center])
    area[:, 0] *= np.where(side * area[:, 0] < 0.0, ease((side * u - 141.0) / 34.0), 1.0)
    q += area
    A = adjacency(faces, len(v))
    norm = A.sum(1).A1
    for _ in range(5):
        lap = hot[:, None] * (A @ q / norm[:, None] - q)
        q += 0.49 * lap
        q -= 0.40 * hot[:, None] * (A @ q / norm[:, None] - q)
    return q


def forearm(a):
    p = a.by_name("Skin")
    B = np.linalg.inv(Rig(a.g).ibm)
    for v, t, r, b, w in pieces(p, B):
        q = sports_arm(v, t)
        # Ease into the bend early so the forearm does not form a ledge in a seated pose.
        j = 16 if v[:, 0].mean() < 0 else 7
        d = q[:, 1] - B[j, 1, 3] * 1000.0
        close = ease((d + 143.0) / 46.0) * ease((82.0 - d) / 74.0)
        follow = 0.5 - 0.5 * np.tanh(d / 68.0)
        delta = close * (follow - w[:, j])
        w[:, j] += delta
        w[:, j - 1] -= delta
        bind(p, r, b, w)
        p["POSITION"][r] = q[b] * 0.001
        surface(p, r, vertex_normals(q, t)[b], ease(np.linalg.norm(q - v, axis=1)[b] / 1.0))
