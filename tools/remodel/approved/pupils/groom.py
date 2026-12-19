"""R05 male crown, bangs and tapered sideburns. Keep the four-corner UV rings."""

import numpy as np
from finish_mesh import bell, ease, unit
from scipy.ndimage import gaussian_filter1d as blur
from scipy.spatial import cKDTree

from .parts import head, piece

C = np.array([1.0, 1606.0, -68.0])


def skin_depth(v, f):
    # Interpolate natural volume from the scalp and the top of the painted hair.
    tri = v[f]
    P = np.vstack([v, tri.mean(1), 0.5 * (tri[:, [0, 1, 2]] + tri[:, [1, 2, 0]]).reshape(-1, 3)])
    P = P[P[:, 1] > 1515.0]
    S = P - C
    rad = np.linalg.norm(S, axis=1)
    tree = cKDTree(unit(S))

    def inner(U):
        d, k = tree.query(U, k=6)
        return (rad[k] / (0.006 + d) ** 2).sum(-1) / ((0.006 + d) ** -2).sum(-1)

    return inner


def frame(q):
    # A rotation-minimising frame avoids twists across the part or crown.
    T = unit(np.gradient(q, axis=1))
    up = unit(q - C)
    S = unit(np.cross(T, up))
    for i in range(1, q.shape[1]):
        last = S[:, i - 1]
        guide = unit(last - T[:, i] * np.sum(last * T[:, i], axis=1, keepdims=True))
        S[:, i] = unit(guide * 0.81 + S[:, i] * 0.19)
    O = unit(np.cross(S, T))
    return S, O


def groom(src, start, shell, scalp):
    p = src.mean(2)
    N, n = p.shape[:2]
    t = np.linspace(0, 1, n)[None, :]
    k = np.arange(start, start + N)[:, None]
    x, y, z = p.transpose(2, 0, 1)
    # Lift and fan the visible tips away from the dense hair beneath.
    arch = np.sin(t * np.pi)
    flex = ease((t - 0.11) / 0.86)
    toward = ease((-z - 99.0) / 38.0) * ease((1662.0 - y) / 42.0)
    rim = ease((abs(x) - 44.0) / 27.0) * bell(z, -84.0, 37.0)
    length = 2.6 * np.sin(2.35 * k) + 2.2 * np.cos(4.7 * k + 2.2)
    length += (1.4 - 0.92 * np.sin(k * 0.98)) * (1 if start == 244 else 0)
    sway = np.sin(k * 1.68) * 1.77 + np.cos(k * 3.58) * 2.1
    off = (0.35 + (0.5 + 0.5 * np.sin(k * 1.33)) ** 2) * arch
    path = p.copy()
    side, _ = frame(p)
    path += (
        side * (arch * (1.7 * np.sin(2.6 * k) + 2.4 * np.cos(0.73 * k)) + flex * sway)[:, :, None]
    )
    path[:, :, 1] += flex * length
    path[:, :, 0] -= 0.04 * rim * (x + 3.0)
    path[:, :, 1] += (0.22 + flex) * 2.2 * toward
    path[:, :, 2] -= (2.0 * arch + 1.1 * flex) * toward
    w = unit(path - C)
    R = np.linalg.norm(path - C, axis=2)
    surface = shell(w)
    skin = scalp(w)
    if start != 340:
        broad = np.maximum(surface, skin + 0.62)
        offset = (1.24 + 1.74 * np.cos(k * 3.41) + 2.6 * arch + off) * ease(t / 0.57)
        offset += (np.sin(0.53 * k) ** 6) * 3.53 * np.sin(t * 2.35)
        height = blur(broad, 0.82, axis=1, mode="nearest")
        new = np.maximum(R + 0.64 * off, height + offset)
        new = blur(new, 0.56, axis=1, mode="nearest")
        new[:, 0] = np.minimum(R[:, 0], broad[:, 0] - 6.7)
        new[:, 1] = 0.27 * new[:, 0] + 0.58 * new[:, 1] + 0.15 * new[:, 2]
        path = w * new[:, :, None] + C
    else:
        path += 2.25 * off[:, :, None] * w
    path[:, 1:-1] = 0.67 * path[:, 1:-1] + 0.165 * (path[:, :-2] + path[:, 2:])
    if start >= 244:
        x, y, z = path.copy().transpose(2, 0, 1)
        inner = ease((abs(x) - 38.0) / 17.0) * ease((z + 151.0) / 21.0) * ease((1599.0 - y) / 13.0)
        # Separate the tips from the temple without pulling up any of the roots.
        rail = (
            68.5
            + 1.41 * np.sign(x)
            + 0.014 * (-z - 72.0)
            + 1.28 * np.sin(k * 1.26)
            + 0.58 * np.sin(k * 0.31)
        )
        path[:, :, 0] += np.sign(x) * inner * np.maximum(0.0, rail - abs(x))
        path[:, :, 1] += 1.17 * inner * np.cos(k * 0.86)
    if start == 340:
        v = path[:, 0] - C
        depth = np.maximum(0.0, np.linalg.norm(v, axis=1) - shell(unit(v)) + 4.3)
        path[:, :2] -= (
            depth[:, None, None] * unit(v)[:, None, :] * np.array([1.0, 0.39])[None, :, None]
        )
    path[:, :, 1] -= ease((path[:, :, 1] - 1714.0) / 15.0) * 3.0
    # Pull four loose tips over the helix. Leave the roots and
    # the visible wisps on either side of the ear in place.
    if start == 0:
        for strand, distance in ((28, -6.8), (91, 5.8), (167, 6.6), (173, -5.8)):
            path[strand, :, 0] += distance * ease((t[0] - 0.49) / 0.46)
    # A few shallow clumps at the crown catch the rim light.
    lift = ease((path[:, :, 1] - 1662.0) / 40.0) * ease(t / 0.48)
    path[:, :, 1] += (np.sin(k * 2.32 + 0.7) ** 6 * 3.3 - 1.05) * lift
    path[:, :, 0] += np.sin(k * 2.12 + t * 2.5) * 3.1 * lift
    if start == 244:
        path[:, :, 1] += flex * 3.03 * np.sin(k * 2.68)
        path[:, :, 2] -= arch * 2.6 * np.cos(k * 0.94)

    # Preserve the original UV rings, but shape the ellipse in the transported frame.
    S, O = frame(path)
    twist = (0.47 * np.sin(0.87 * k) + 0.33 * np.cos(2.07 * k)) * t
    s = S * np.cos(twist[:, :, None]) + O * np.sin(twist[:, :, None])
    nrm = O * np.cos(twist[:, :, None]) - S * np.sin(twist[:, :, None])
    broad = np.linalg.norm(src[:, :, 0] - src[:, :, 2], axis=2) * 0.5
    depth = np.linalg.norm(src[:, :, 1] - src[:, :, 3], axis=2) * 0.5
    width = (0.83 + 0.16 * np.cos(k * 1.61)) * (1.22 if start == 244 else 1.06)
    broad = np.maximum(0.046, broad * width)
    depth = np.maximum(0.033, np.maximum(0.37 * broad, 0.89 * depth))
    offset = np.stack(
        [
            s * broad[:, :, None],
            nrm * depth[:, :, None],
            -s * broad[:, :, None],
            -nrm * depth[:, :, None],
        ],
        axis=2,
    )
    delta = unit(path - C)
    base = unit(delta * 0.81 + unit(np.cross(S, unit(np.gradient(path, axis=1)))) * 0.19)
    normals = unit(0.80 * base[:, :, None] + 0.36 * unit(offset))
    return path[:, :, None] + offset, normals


def apply(a):
    p = a.by_name("R05_Fringe")
    base = p["POSITION"].astype(float).reshape(-1, 4, 3) * 1000.0
    ran, skin = skin_depth(*piece(a, "Skin", 3164)[1:3]), skin_depth(*head(a)[1:3])
    u = 0
    vv = []
    nn = []
    for start, n, count in [(0, 8, 175), (175, 8, 69), (244, 9, 96), (340, 7, 28)]:
        end = u + n * count
        q, N = groom(base[u:end].reshape(count, n, 4, 3), start, ran, skin)
        vv.append(q.reshape(-1, 3))
        nn.append(N.reshape(-1, 3))
        u = end
    if u != len(base):
        raise ValueError("R05 hair ring count")
    p["POSITION"][:] = np.vstack(vv) * 0.001
    p["NORMAL"][:] = np.vstack(nn)
