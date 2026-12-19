"""R01–03. Fit the trouser opening, articulate the toe and level the heel.

Use the long axis of the original sole. Transfer the same fit through
the sock and ankle, with a fade-out below the knee.
"""

import numpy as np
from clearance import Rig
from finish_mesh import ease
from meshutil import vertex_normals

from .condition import constrain
from .sportswear import partslist, prune, rig, surface
from .waist import cutline


def tailor(a, role):
    name = cutline(role)
    B = np.linalg.inv(Rig(a.g).ibm)[:, :3, 3] * 1e3
    p, V, T, u, f, b, l = partslist(a, name)
    for i, count in enumerate(np.bincount(l)):
        if count not in [144, 653, 717, 3485]:
            continue
        mask = l == i
        s = mask[b]
        back = (np.cumsum(mask) - 1)[b[s]]
        v = u[mask]
        q = v.copy()
        t = (np.cumsum(mask) - 1)[f[mask[f].all(1)]]
        w = np.zeros((len(v), len(B)))
        w[back] = (p["WEIGHTS_0"][s, :, None] * np.eye(len(B))[p["JOINTS_0"][s]]).sum(1)
        sx = v[:, 0] > 0.0
        ankle = np.where(sx, 12, 21)
        x, y, z = (v - B[ankle]).T
        if count == 3485:
            fringe = ease((158.0 - y) / 146.0)
            left = role in ("lin", "class_boy", "class_girl")
            stretch = np.where(sx, 9.0 if left else 11.4, 6.1)
            q[:, 0] += (x * 0.069 + np.where(sx, 0.35, -0.15)) * fringe
            q[:, 2] += z * 0.08 * fringe
            inside = ease((np.where(sx, -x, x) - 4.0) / 25.0) * ease((z + 7.0) / 40.0)
            q[:, 2] += np.where(sx, 17.0, 11.0) * inside * fringe
            q[:, 0] += np.where(sx, -1.0, 1.0) * stretch * inside * fringe
            front = np.where(sx, 21.0 if left else 25.0, 28.0 if left else 26.0)
            lead = np.where(sx, 69.0, 58.0)
            rise = front * ease((-z - 3.0) / lead)
            q[:, 1] += fringe * (rise - 9.5 + 10.0 * inside)
        if count == 144:
            q[:, 0] -= 0.127 * x
            q[:, 2] -= 0.147 * z
        constrain(v, t, q, min_area=0.12, min_cos=0.12, verbose=False)
        active = ease((210.0 - y) / 50.0) if count == 3485 else np.ones(len(q))
        turn = 0.70 * ease((141.0 - (q[:, 1] - B[ankle, 1])) / 108.0)
        shoe = count in [653, 717]
        if shoe:
            turn = 1.0 - (1.0 - turn) * ease((q[:, 1] - 23.0) / 47.0)
        toe = ease((-z - 72.0) / 90.0) if shoe else np.zeros(len(v))
        new = np.zeros_like(w)
        for k, r in [(11, sx), (20, ~sx)]:
            new[:, k] = r * (1.0 - turn) * (1.0 - toe)
            new[:, k + 1] = r * turn * (1.0 - toe)
            new[:, k + 2] = r * toe
        weights = prune(w + active[:, None] * (new - w))
        reg = s.copy()
        idx = active[back] > 0.0
        reg[s] = idx
        J = back[idx]
        rig(p, reg, weights[J])
        p["POSITION"][reg] = q[J] * 0.001
        surface(p, reg, vertex_normals(q, t)[J], ease(np.linalg.norm(q - v, axis=1)[J] / 1.22))


def last(a, role):
    size, span, rise, angle = dict(
        lin=(265.0, 108.0, 131.0, 6.5),
        shen=(260.0, 102.0, 134.0, 6.0),
        class_boy=(263.0, 106.0, 130.0, 5.4),
        class_girl=(246.0, 99.0, 121.0, 4.65),
        qiao=(241.0, 99.0, 121.0, 3.7),
    )[role]
    name = cutline(role)
    p, V, T, u, f, b, l = partslist(a, name)
    B = np.linalg.inv(Rig(a.g).ibm)[:, :3, 3] * 1e3
    rank = np.bincount(l)[l]
    q = u.copy()
    shoes = np.isin(rank, [653, 717])
    gear = (rank == 144) | (rank == 3485) | shoes
    for s, k in [(1.0, 12), (-1.0, 21)]:
        side = s * u[:, 0] > 0.0
        origin = B[k]
        M = shoes & side
        v = u[M]
        xz = (v - origin)[:, [0, 2]]
        n = np.linalg.eigh(np.cov(xz.T))[1][:, 1]
        n *= np.sign(n[1])
        old = np.array([[n[1], n[0]], [-n[0], n[1]]])
        z = -s * np.deg2rad(angle)
        new = np.array([[np.cos(z), np.sin(z)], [-np.sin(z), np.cos(z)]])
        bounds = xz @ old
        gain = np.array([span, size]) / np.ptp(bounds, axis=0)
        m = gear & side & (u[:, 1] < 362.0)
        source = u[m]
        h = (source - origin)[:, [0, 2]] @ old
        g = h * gain
        g[:, 1] += size * 0.244 - bounds[:, 1].max() * gain[1]
        t = g @ new.T + origin[[0, 2]]
        target = source.copy()
        target[:, 0] = t[:, 0]
        target[:, 2] = t[:, 1]
        target[:, 1] *= rise / v[:, 1].max()
        if role != "qiao":
            # support heel and ball, leave the toe spring free
            axis = g[:, 1]
            y = target[:, 1]
            floor = (4.9 - 1.85 * s) + (axis + 63.0) * 0.068
            floor += 1.2 if role == "lin" and s < 0.0 else 0.0
            lift = ease((-axis - 133.0) / 46.0) * 2.0
            target[:, 1] += (lift - floor) * ease((80.0 - y) / 52.0)
        target[:, 1] += (0.4 - target[shoes[m], 1].min()) * ease((85.0 - target[:, 1]) / 47.0)
        mix = np.where(shoes[m], 1.0, ease((339.0 - source[:, 1]) / 175.0))
        q[m] += (target - u[m]) * mix[:, None]
    active = gear & (u[:, 1] < 365.0)
    idx = active[b]
    p["POSITION"][idx] = q[b[idx]] * 0.001
    surface(p, idx, vertex_normals(q, f)[b[idx]], ease(np.linalg.norm(q - u, axis=1)[b[idx]] / 1.6))
