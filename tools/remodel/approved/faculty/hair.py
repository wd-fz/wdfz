"""Refit the scalp and comb the existing 701 strands along guides."""

import numpy as np
from pupils.shape import (
    avg,
    bvh,
    ease,
    gentle,
    repair,
    unit,
)
from scipy.interpolate import CubicSpline, PchipInterpolator
from scipy.ndimage import gaussian_filter1d

from .topology import loops, order


def turn(v, t):
    edge = next(loops(t))
    ids = np.r_[np.arange(100, 175), np.arange(211, 294)]
    level = order(v, t, edge)
    curve = np.array(
        [
            [100, 73.0, 1610.0, 1.0],
            [110, 74.0, 1614.0, -13.0],
            [119, 73.0, 1611.0, -29.0],
            [127, 71.0, 1608.0, -38.0],
            [138, 70.1, 1594.0, -47.0],
            [147, 69.1, 1585.0, -53.0],
            [151, 68.6, 1587.0, -55.0],
            [156, 68.0, 1602.0, -57.0],
            [162, 68.5, 1624.0, -59.0],
            [169, 69.0, 1655.0, -62.0],
            [174, 72.0, 1664.0, -57.0],
            [211, 65.0, 1667.0, -69.0],
            [218, 67.0, 1641.0, -62.0],
            [226, 67.0, 1617.0, -59.0],
            [234, 67.2, 1592.0, -56.0],
            [238, 68.3, 1584.0, -53.0],
            [243, 69.0, 1588.0, -49.0],
            [250, 69.2, 1602.0, -45.0],
            [258, 70.0, 1607.0, -39.0],
            [270, 71.8, 1611.0, -30.0],
            [282, 73.4, 1615.0, -17.0],
            [293, 74.0, 1616.0, -6.0],
        ]
    )
    target = PchipInterpolator(curve[:, 0], curve[:, 1:], axis=0)(ids)
    target[:, 0] *= np.sign(v[edge[ids], 0])
    rate = ease((ids - 100.0) / 8.0) * ease((174.0 - ids) / 8.0) + ease((ids - 211.0) / 7.0) * ease(
        (294.0 - ids) / 6.0
    )
    push = (target - v[edge[ids]]) * rate[:, None]
    offset = np.zeros_like(v)
    A = avg(t, len(v))
    for it in range(86):
        offset = 0.976 * (A @ offset)
        offset[edge] = 0.0
        offset[edge[ids]] = push
    q = v + offset
    x, y, z = q.T.copy()
    limit = 72.1 + 0.032 * (z + 57.0) + 0.0048 * (y - 1618.0) ** 2
    overlap = np.maximum(0.0, np.abs(x) - limit) * ease((-z - 6.0) / 22.0) * ease((z + 86.0) / 19.0)
    q[:, 0] -= np.sign(x) * overlap
    # Soften the solid scalp contour without disturbing the parting.
    gentle(t, q, 0.36 * ease((level - 1.0) / 3.0) * ease((9.0 - level) / 3.0) + 0.12, 3)
    return repair(v, t, q, 0.24)


def scalp(q, v, t, skin, faces):
    from mathutils import Vector

    tree = bvh(skin, faces)
    A = avg(t, len(v))
    ids = next(loops(t))
    level = order(v, t, ids)

    def nearest(q):
        a = [tree.find_nearest(Vector(p)) for p in q]
        pt, n, f, d = zip(*a)
        h = np.array(pt)
        n = np.array(n)
        delta = q - h
        return np.sum(n * delta, axis=1), n

    for it in range(7):
        dist, n = nearest(q)
        normal = unit(0.25 * n + 0.75 * unit(q - [0.0, 1626.0, -9.0]))
        target = -0.42 + 1.41 * ease(level / 2.4)
        need = np.maximum(0.0, (target - dist))
        need[ids] = target[ids] - dist[ids]
        for j in range(2):
            spread = A @ need
            need = 0.36 * need + 0.64 * spread
        if it > 0:
            need = np.maximum(need, target - dist)
        need[ids] = 0.73 * need[ids] + 0.27 * (target[ids] - dist[ids])
        q += 0.47 * need[:, None] * normal
        gentle(t, q, 0.095 * ease((4.0 - level) / 4.0), 2)
    q = repair(v, t, q, 0.23)
    for _ in range(6):
        c = np.array(bvh(q, t).overlap(tree), int)
        m = c[level[t[c[:, 0]]].min(1) > 1]
        if not len(m):
            break
        w = np.zeros(len(q))
        w[t[m[:, 0]]] = 0.55
        for j in range(3):
            w = np.maximum(w, 0.73 * (A @ w))
        w[ids] = 0.0
        q += w[:, None] * unit(q - [0.0, 1626.0, -9.0])
        q = repair(v, t, q, 0.23)
    return q


# Three-dimensional splines from crown to tips. Each guide includes bundle
# spread (mm), grey content (fraction of the existing palette) and loft (mm).
SWEEP = (
    (6, 0.34, 4.4, (-32, 1705, -71), (-19, 1732, -48), (16, 1735, -40), (61, 1700, -50)),
    (5, 0.31, 3.2, (-38, 1700, -71), (-21, 1725, -77), (20, 1723, -74), (70, 1682, -56)),
    (6, 0.37, 3.4, (-36, 1700, -73), (-6, 1714, -88), (42, 1701, -85), (70, 1670, -60)),
    (6, 0.29, 2.9, (-34, 1707, -65), (3, 1720, -85), (51, 1702, -68), (82, 1661, -44)),
    (5, 0.35, 3.8, (-34, 1719, -47), (-4, 1735, -37), (56, 1715, -44), (83, 1651, -29)),
    (7, 0.29, 2.1, (-37, 1720, -34), (-6, 1735, -13), (51, 1713, -13), (83, 1667, -31)),
    (5, 0.41, 3.7, (-31, 1718, -50), (-10, 1737, -36), (20, 1732, -8), (65, 1707, 11)),
)
PART = (
    (5, 0.31, 2.9, (-32, 1703, -74), (-51, 1704, -64), (-74, 1680, -40), (-86, 1637, 21)),
    (5, 0.39, 2.5, (-36, 1700, -82), (-61, 1691, -66), (-77, 1664, -48), (-80, 1639, -6)),
    (6, 0.28, 2.1, (-33, 1704, -78), (-63, 1701, -55), (-81, 1674, -8), (-83, 1637, 34)),
    (5, 0.36, 3.2, (-36, 1711, -60), (-44, 1720, -37), (-74, 1693, 4), (-86, 1640, 12)),
    (7, 0.34, 2.4, (-33, 1719, -34), (-47, 1713, -16), (-74, 1681, -10), (-78, 1663, 48)),
    (5, 0.29, 2.4, (-30, 1728, -20), (-46, 1716, 3), (-61, 1690, 37), (-65, 1664, 62)),
)
FORELOCK = (
    (4, 0.27, 3.1, (-33, 1703, -78), (-4, 1709, -92), (25, 1697, -100), (49, 1662, -93)),
    (4, 0.30, 2.3, (-35, 1706, -71), (2, 1719, -85), (48, 1690, -82), (66, 1660, -75)),
    (3, 0.31, 2.6, (-22, 1701, -89), (0, 1701, -97), (17, 1684, -101), (32, 1666, -99)),
    (4, 0.37, 3.3, (-29, 1702, -83), (8, 1702, -94), (36, 1688, -94), (52, 1658, -86)),
)
TEMPLE = (
    (5, 0.71, 3.1, (54, 1681, -70), (73, 1666, -60), (78, 1647, -46), (78, 1621, -37)),
    (5, 0.77, 2.2, (60, 1663, -68), (77, 1646, -48), (74, 1628, -25), (75, 1619, 3)),
    (3, 0.61, 1.4, (64, 1659, -63), (75, 1632, -52), (70, 1609, -50), (69, 1587, -54)),
    (3, 0.61, 1.2, (65, 1654, -64), (72, 1625, -44), (71, 1606, -44), (69, 1586, -49)),
    (5, 0.41, 1.6, (68, 1663, -59), (77, 1645, -30), (79, 1634, 13), (74, 1600, 29)),
    (5, 0.37, 2.1, (66, 1682, -43), (83, 1655, -12), (83, 1631, 39), (68, 1598, 60)),
)
REAR = (
    (10, 0.29, 2.64, (9, 1731, -3), (39, 1720, 40), (65, 1672, 62), (69, 1611, 62)),
    (10, 0.22, 1.6, (19, 1724, 28), (53, 1695, 31), (70, 1641, 51), (49, 1573, 58)),
    (6, 0.33, 2.4, (42, 1705, 39), (48, 1662, 69), (31, 1610, 78), (31, 1551, 46)),
    (6, 0.38, 1.3, (75, 1642, 25), (58, 1613, 57), (49, 1568, 46), (37, 1544, 32)),
)
NAPE = (
    (7, 0.35, 2.2, (-30, 1706, 49), (-3, 1669, 80), (23, 1609, 77), (12, 1530, 44)),
    (8, 0.27, 1.6, (-18, 1712, 44), (-26, 1682, 74), (-29, 1627, 74), (-26, 1539, 37)),
    (10, 0.31, 2.3, (7, 1711, 49), (-5, 1661, 83), (-9, 1610, 77), (-2, 1532, 43)),
)


def directions():
    rng = np.random.default_rng(2461)
    comb = (
        (SWEEP, 20, 1),
        (PART, 18, 1),
        (FORELOCK, 18, 1),
        (TEMPLE, 18, 1),
        (TEMPLE, 18, -1),
        (REAR, 15, 1),
        (REAR, 15, -1),
        (NAPE, 15, 1),
    )
    for section, count, side in comb:
        for sigma, tone, lift, *path in section:
            mid = np.array(path, dtype=float) * [side, 1.0, 1.0]
            if section is TEMPLE and side < 0:
                mid[:, 2] -= 1.7
            group = rng.normal(0.0, sigma * 0.67, (4, 4, 3))
            for k in range(count):
                control = (
                    mid
                    + group[k % 4]
                    + rng.normal(0.0, sigma * 0.53, (4, 3))
                    + rng.normal(0.0, sigma * 0.55, (1, 3))
                )
                control[0] = 0.63 * control[0] + 0.37 * mid[0]
                colour = tone * rng.uniform(0.74, 1.33)
                if k in (1, 11):
                    colour += 0.242
                if k == 2 and section is SWEEP:
                    colour += 0.27
                loft = lift * rng.uniform(0.53, 1.24)
                if section in (SWEEP, PART) and k in (2, 9):
                    loft *= 2.38
                if section is TEMPLE:
                    colour = 0.91 * colour + 0.16
                if section in (SWEEP, PART) and k in (1, 7, 11):
                    colour += 0.131
                    loft *= 1.57
                width = rng.uniform(0.14, 0.46)
                if section in (NAPE, REAR):
                    width *= 0.68
                if section is TEMPLE:
                    width *= 1.24
                if section is FORELOCK:
                    width *= 0.72
                yield control, np.clip(colour, 0.09, 0.98), loft, width


def release(q, center, crown, profile):
    # Let a lock emerge once at the root. Keep the rest clear of the
    # underlying mass even where a chord cuts across a local ridge.
    k = np.arange(q.shape[0])[:, None] * 30 + np.arange(14) * 2
    poly = np.stack(
        (np.stack((k, k + 1, k + 2), axis=2), np.stack((k + 1, k + 3, k + 2), axis=2)), axis=2
    ).reshape(-1, 3)

    def ribbon():
        n = unit(q - center)
        tangent = unit(np.gradient(q, axis=1))
        flank = unit(np.cross(n, tangent))
        off = flank * profile[..., None]
        return np.stack((q - off, q + off), axis=2).reshape(-1, 3)

    for step in range(58):
        h = ribbon()
        tangent = unit(np.diff(q, axis=1))
        dots = (tangent[:, 1:] * tangent[:, :-1]).sum(2)
        soften = ease((0.83 - dots) / 0.52)
        if soften.max() > 0.06 and step < 24:
            q[:, 1:-1] += 0.62 * soften[..., None] * (0.5 * (q[:, 2:] + q[:, :-2]) - q[:, 1:-1])
            h = ribbon()
        cross = np.array(bvh(h, poly).overlap(crown), int).reshape(-1, 2)[:, 0]
        contact = np.unique(cross[cross % 28 >= 4] // 2)
        if not len(contact):
            return h
        i, j = np.divmod(contact, 14)
        mask = np.zeros(q.shape[:2])
        mask[i, j] = 1.0
        mask[i, j + 1] = 1.0
        falloff = gaussian_filter1d(mask, 1.35, axis=1, mode="nearest")
        weight = 0.36 * mask + 0.69 * falloff
        weight[:, 0] = 0.0
        q += (0.36 * weight)[..., None] * unit(q - center)
    raise ValueError("unresolved hair contour")


def comb(cap, f, head, t):
    from mathutils import Vector

    center = np.array([0.0, 1623.0, -9.0])
    rows, colors, loft, width = map(np.asarray, zip(*directions()))
    u = np.linspace(0.0, 1.0, 15)
    guide = CubicSpline([0.0, 0.33, 0.66, 1.0], rows, axis=1, bc_type="natural")(u)
    center = center + np.array([0.0, -77.0, 0.0]) * ease((1620.0 - guide[..., 1:2]) / 78.0)
    rays = unit(guide - center)
    crown = bvh(cap, f)
    skull = bvh(head, t)

    def depth(start, ray):
        p = Vector(start + ray * 180.0)
        d = Vector(-ray)
        a = crown.ray_cast(p, d, 160.0)[-1]
        b = skull.ray_cast(p, d, 160.0)[-1]
        if a is not None:
            return 180.0 - a
        if b is None:
            raise ValueError(ray)
        return 180.0 - b

    r = np.array([depth(c, a) for c, a in zip(center.reshape(-1, 3), rays.reshape(-1, 3))]).reshape(
        rays.shape[:-1]
    )
    arc = loft[:, None] * np.sin(np.pi * (u**0.84) * 0.91)
    # Follow the outer contour gently, tuck each root just below it and
    # loosen the ends without changing the silhouette near the temples.
    radial = gaussian_filter1d(r, 0.88, axis=1, mode="nearest")
    radial = np.maximum(radial, r - 0.12) + arc + 0.51 * np.sin(np.pi * u**1.36)
    radial[:, 0] = r[:, 0] - 1.31
    q = center + radial[..., None] * rays
    q[:, 1:-1] = 0.31 * gaussian_filter1d(q, 0.77, axis=1)[:, 1:-1] + 0.69 * q[:, 1:-1]
    x, y, z = q.transpose(2, 0, 1)
    keep = (
        ease((y - 1603.0) / 7.0)
        * ease((1631.0 - y) / 10.0)
        * ease((-z - 1.0) / 14.0)
        * ease((z + 77.0) / 17.0)
    )
    q[:, :, 0] += (
        0.79
        * np.sign(x)
        * ease((1604.0 - y) / 10.0)
        * ease((-z - 39.0) / 8.0)
        * ease((np.abs(x) - 52.0) / 9.0)
    )
    q[:, :, 0] -= keep * np.sign(x) * np.maximum(0.0, np.abs(x) - 73.44)
    for _ in range(4):
        dp = unit(np.diff(q, axis=1))
        blend = ease((0.78 - (dp[:, 1:] * dp[:, :-1]).sum(2)) / 0.68)
        q[:, 1:-1] += 0.69 * blend[..., None] * (0.5 * (q[:, :-2] + q[:, 2:]) - q[:, 1:-1])
    profile = width[:, None] * (0.09 + 0.95 * np.sin(np.pi * (u**0.71)))
    # Leave room for skin motion at the nape. Hair follows the head,
    # whereas the nape gradually takes some of its rotation from the neck.
    nape = ease((1568.0 - q[..., 1]) / 28.0) * ease((q[..., 2] - 8.0) / 21.0)
    q += 1.13 * nape[..., None] * unit(q - center)
    hair = release(q, center, crown, profile)
    shades = colors[:, None] * (0.80 + 0.21 * np.sin(np.pi * u) + 0.06 * u)
    return hair, np.clip(np.repeat(shades.ravel(), 2), 0.08, 0.964)
