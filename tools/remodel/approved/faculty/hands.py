"""Bend each finger and fit the supporting pads in reading space."""

import numpy as np
from meshutil import adjacency
from pupils.shape import bell, ease, gentle
from scipy.sparse.csgraph import connected_components, dijkstra


def digits(v, t):
    # Use geodesics to keep the four digital webs distinct.
    A = adjacency(t, len(v)).tocsr()
    i, j = A.nonzero()
    A = A.astype(float)
    A.data[:] = np.linalg.norm(v[i] - v[j], axis=1)
    roots = []
    for side in [1, -1]:
        mask = v[:, 0] * side > 0
        for threshold in [825.0, 797.0]:
            sel = np.flatnonzero(mask & (v[:, 1] < threshold))
            groups, j = connected_components(A[sel][:, sel])
            sub = [sel[j == i] for i in range(groups) if (j == i).sum() > 32]
            sub.sort(key=lambda q: v[q, 2].mean())
            for m in sub[:1] if threshold == 825.0 else sub:
                roots.append(m[v[m, 1].argmin()])
    if len(roots) != 10:
        raise ValueError("digit tips")
    path = dijkstra(A, indices=roots)
    return path


def palm(v, t):
    path = digits(v, t)
    label = path.argmin(0) % 5
    x, y, z = v.T
    q = v.copy()
    # Round the fingers towards the palm, from index to little finger.
    for i, dist, reach, width, tip, radius in [
        (1, 48.0, 8.8, 7.0, -53.0, 1.20),
        (2, 63.0, 12.0, 9.2, -28.0, 1.23),
        (3, 54.0, 12.0, 11.1, -7.4, 1.20),
        (4, 31.0, 13.0, 10.4, 6.7, 1.14),
    ]:
        inside = (label == i) * ease((799.0 - y) / max(18.0, 0.61 * dist))
        weight = np.clip((803.0 - y) / dist, 0.0, 1.0)
        q[:, 0] -= np.sign(x) * inside * reach * (0.23 + 0.77 * weight**1.6)
        q[:, 1] -= width * inside * (0.27 + 0.73 * weight)
        q[:, 2] += inside * ((radius - 1.0) * (z - tip) + [0.0, 4.1, -1.8, -5.2, -2.4][i])
    thumb = path[[0, 5]].min(0)
    u = ease((69.0 - thumb) / 45.0)
    q[:, 0] += (3.8 + 0.06 * (z + 80.0)) * np.sign(x) * u
    q[:, 1] -= 1.9 * u
    q[:, 2] += 3.48 * u
    # Follow the separate arcs of the interphalangeal joints.
    for i, px, py, theta, dist in [
        (1, 207.0, 780.0, 10.0, 32.0),
        (2, 203.0, 773.0, 14.0, 36.0),
        (3, 204.0, 777.0, 16.0, 34.0),
        (4, 204.0, 795.0, 13.0, 24.0),
    ]:
        along = path[[i, i + 5]].min(0)
        flex = ease((dist + 7.0 - along) / 17.0) * np.deg2rad(theta)
        ax = np.abs(q[:, 0]) - px
        ay = q[:, 1] - py
        q[:, 0] += np.sign(x) * (np.sin(flex) * ay + (np.cos(flex) - 1.0) * ax)
        q[:, 1] += -np.sin(flex) * ax + (np.cos(flex) - 1.0) * ay
    long = ease((63.0 - thumb) / 60.0)
    q[:, 0] -= 4.4 * long * np.sign(x)
    q[:, 1] -= 17.1 * long
    q[:, 2] += 4.6 * long
    q[:, 0] += (
        np.sign(x)
        * 2.8
        * bell(y, 803.0, 11.0)
        * ease((np.abs(x) - 221.0) / 12.0)
        * (1.0 + 0.32 * np.cos(z * 0.36))
    )
    delta = q - v
    gentle(t, delta, 0.86 * bell(thumb, 48.0, 19.0), 6)
    q = v + delta
    gentle(t, q, 0.21 * ease((816.0 - y) / 20.0), 2)
    return q


def grip(p, r, b, v, t):
    x, y, z = v.T
    w = ease((824.0 - y) / 47.0)
    thumb = ease((-z - 48.0) / 15.0) * ease((y - 764.0) / 20.0)
    weight = w + thumb * (0.36 - w) * ease((869.0 - y) / 27.0)
    hand = np.where(x > 0.0, 8, 17)
    source = np.flatnonzero(r)[y[b] < 880.0]
    i = b[y[b] < 880.0]
    p["JOINTS_0"][source] = np.c_[hand[i], hand[i] + 1, np.zeros((len(i), 2))]
    p["WEIGHTS_0"][source] = np.c_[1.0 - weight[i], weight[i], np.zeros((len(i), 2))]


def press(v, t, pose, hinge=-52.0, height=1270.0, pitch=0.17):
    # Inverse transform from each cover tangent to the unposed finger pads.
    # The outer 52 mm of the cover are rigid in the palm's coordinates.
    path = digits(v, t)
    lift = path.argmin(0)
    q = palm(v, t)
    support = np.array([0.253, 0.563])  # right (+X) and left (-X) side of the spine
    for _ in range(6):
        temp = {"JOINTS_0": np.zeros((len(v), 4), int), "WEIGHTS_0": np.zeros((len(v), 4))}
        temp["JOINTS_0"][:, 0] = np.where(v[:, 0] > 0, 8, 17)
        temp["WEIGHTS_0"][:, 0] = 1.0
        grip(temp, np.ones(len(v), bool), np.arange(len(v)), q, t)
        transforms = np.einsum("ij,ijkl->ikl", temp["WEIGHTS_0"], pose[temp["JOINTS_0"]])
        read = np.einsum("ijk,ik->ij", transforms[:, :3], np.c_[q, np.full(len(q), 1000.0)])
        for i in range(10):
            side = 1 if i < 5 else -1
            s = support[i // 5]
            n = np.array([-side * s, 1.0, pitch])
            gap = (
                height + (read[:, 0] - hinge) * side * s - pitch * (read[:, 2] + 395.0) - read[:, 1]
            )
            distance = path[i]
            strength = ease(
                (np.array([43.0, 42.0, 52.0, 44.0, 28.0])[i % 5] - distance)
                / [28.0, 20.0, 20.0, 20.0, 20.0][i % 5]
            )
            group = (lift == i) & (strength > 0.63)
            target = [0.14, 0.11, 0.13, 12.0, 34.0][i % 5]
            pad = gap[group].min() - target
            step = np.clip(pad, -4.6, 4.6)
            if i % 5 in [3, 4]:
                step = np.clip(step * 0.52, -0.53, 1.38)
            grad = np.einsum("i,vij->vj", n, transforms[:, :3, :3])
            q += 0.88 * (strength * step / np.sum(grad**2, axis=1))[:, None] * grad
    return q
