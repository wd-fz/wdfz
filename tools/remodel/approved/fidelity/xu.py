"""R04. Tuck the bob behind the exposed ear, anchoring the thin locks."""

import numpy as np

from atelier.core import band, reshape
from finish_mesh import bell, ease
from portrait.hair import closest
from portrait.xu_mesh import pieces


def contour(x, y, z):
    side = np.sign(x + 2.0)
    radius = abs(x + 2.0)
    outer = ease((radius - 45.0) / 38.0)
    # On this part the short half falls back above the exposed ear.
    top = ease((y - 1595.0) / 89.0)
    inside = ease((y - 1465.0) / 48.0)
    dx = outer * (1.9 * top + 3.4 * bell(y, 1659, 35.0))
    dx += outer * side * 3.9 * bell(y, 1567.0, 49.0)
    dx += outer * ease((x - 23) / 54) * 2.8 * bell(y, 1526.0, 46.0)
    dy = top * (1.6 + 1.7 * bell(x, 21, 37))
    dy += 1.7 * outer * top + 0.82 * top * bell(z, 5, 52)
    dx -= side * 2.85 * bell(y, 1664, 26.0) * ease(radius / 55.0)
    dx += ease((-x - 20.0) / 52) * 4.7 * bell(y, 1505, 31.0) * ease((z + 5.0) / 55)
    # Add depth to the crown. Taper the back towards the nape before
    # the inward turn of the bob to retain clearance from the headband.
    rear = ease((z + 36.0) / 113.0)
    dz = rear * inside * (8.8 + 12.3 * top + 4.1 * bell(y, 1568.0, 38.0))
    dz += 5.3 * top * bell(y, 1663, 23) * ease((z + 65) / 80)
    dz -= 6.4 * bell(y, 1480, 20) * ease((z - 15) / 52)
    front = ease((-z - 44.0) / 64.0)
    dz += front * (7.7 + 4.7 * bell(y, 1595, 38.0) - 6.5 * bell(y, 1681.0, 21.0))
    dz += front * (3.5 * bell(y, 1495.0, 28.0) - 3.1 * bell(y, 1539.0, 14.0))
    # The bridge, eye sockets and chin are part of one volume.
    cheek = ease((radius - 22.0) / 34) * bell(z, -67, 45)
    dx -= side * cheek * 2.1 * bell(y, 1513.0, 24.0)
    dx += side * cheek * 1.5 * bell(y, 1541.0, 24.0)
    dy += 3.51 * bell(y, 1474, 23.0) * front + 1.1 * bell(y, 1512.0, 32) * front
    dz += 3.8 * bell(y, 1472.0, 21.0) * front
    dz += 1.36 * bell(y, 1666, 15) * ease((-z - 54.0) / 35.0)
    dz -= 2.5 * bell(y, 1551, 34.0) * ease((z - 24.0) / 51.0)
    dz += 2.6 * bell(y, 1594, 11) * front
    ear = ease((radius - 56.0) / 20) * bell(z, -10, 29.0) * bell(y, 1553.0, 37.0)
    dx -= side * ear * 1.7
    dz -= ear * 1.05
    dy -= ear * 1.4
    return dx, dy, dz


def hairline(a):
    part = a.by_name("Skin")
    position = part["POSITION"].astype(float) * 1000
    for name, p, mask, _, _, _, _ in pieces(a):
        if name not in ("bob", "sweepL", "sweepR"):
            continue
        x, y, z = position[mask].T
        sign = np.sign(x + 3.0)
        end = ease((1520.0 - y) / 45.0)
        if name == "bob":
            # End the short half in a gentle inward curve, leaving
            # enough room behind the lobe as she rotates her head.
            near = ease((-x - 28.0) / 48) * ease((-z + 47) / 75)
            dx = -sign * end * (3.0 + 2.6 * near)
            dx += (
                sign
                * bell(y, 1585.0, 42.0)
                * ease((abs(x) - 45) / 42)
                * ease((-z + 55.0) / 52)
                * 1.8
            )
            dy = (4.8 + 8.2 * near) * end + 1.6 * bell(y, 1631.0, 17.0) * bell(
                x, -9.0, 27.0
            ) * ease((-z - 67.0) / 26.0)
            dz = near * bell(y, 1517.0, 16.0) * (-1.8)
            # Loosen the crown ridge above the part. At the seam
            # apply exactly the same displacement on both UV charts.
            h = ease((y - 1627.0) / 51)
            dx += h * (1.39 * np.sin(0.068 * z + 0.036 * x) + 2.6 * bell(x, 19, 24))
            dy += h * (
                1.18 * np.sin(0.167 * x + 0.046 * z)
                + 0.98 * np.sin(0.131 * z + 0.04 * x)
            )
            dz -= h * 2.9 * bell(x, 16, 25) * bell(z, -64, 28)
        elif name == "sweepL":
            arc = ease((1600.0 - y) / 73.0)
            dx = -3.3 * arc + 3.4 * ease((1560 - y) / 26)
            dy = -17.2 * arc - 4.1 * bell(y, 1588.0, 20)
            dz = 7.3 * bell(y, 1581.0, 21.0) - 12.9 * ease((1561 - y) / 34.0)
        else:
            dx = 1.9 * ease((1621.0 - y) / 64)
            dz = -2.3 * ease((1627.0 - y) / 58.0)
            dy = -1.8 * ease((1609.0 - y) / 87.0) - 7.8 * bell(y, 1571.0, 15)
        position[mask] += np.c_[dx, dy, dz]
    reshape(part, position, 0.34)


def anchor(q, target):
    """Move a section, keeping the four corners of its root together."""
    v, t = target
    f, n = closest(v, t, q[:, 0].reshape(-1, 3))
    depth = np.einsum("ij,ij->i", f - q[:, 0].reshape(-1, 3), n).reshape(-1, 4)
    choose = np.arange(len(depth)) * 4 + np.argmin(depth, axis=1)
    shift = -n[choose] * np.maximum(0.80 - depth.min(1), 0.0)[:, None]
    along = np.linspace(0.0, 1.0, q.shape[1])
    q += shift[:, None, None, :] * ease(1.0 - along / 0.48)[None, :, None, None]


def tendrils(actor):
    from . import pinna
    from .guides import fit

    hairline(actor)
    pinna.polish(actor.by_name("Skin"), -2.0, 1565.0, -10.0, 0.82, 0.68)
    meshes = {
        name: (v, t)
        for name, _, _, _, v, t, _ in pieces(actor)
        if name in ("bob", "head")
    }
    p = actor.by_name("R04_Locks")
    v = p["POSITION"].astype(float) * 1000
    # Locks which emerge from the crown and fringe. The lengths are
    # different: the finer tips by the ear have 28 knots each.
    for k in range(2):
        d = 1 - 2 * k
        start = k * 3192
        groups = v[start : start + 2520].reshape(42, 15, 4, 3)
        loose = v[start + 2520 : start + 3192].reshape(6, 28, 4, 3)
        i = np.arange(42)[:, None]
        t = np.linspace(0.0, 1.0, 15)[None, :]
        _x, y, z = groups.mean(2).transpose(2, 0, 1)
        roll = ease((1510 - y) / 40.0)
        wave = np.sin(np.pi * t)
        front = ease((-z + 47.0) / 75.0)
        groups[:, :, :, 1] += (roll * (5.1 + 4.9 * k * front + 1.2 * np.sin(i * 1.17)))[
            :, :, None
        ]
        groups[:, :, :, 0] += (
            d * (wave * 1.1 * np.cos(i * 0.63 + t * 6.2) - roll * (3.3 + 1.6 * front))
        )[:, :, None]
        high = ease((y - 1580) / 61.0)
        groups[:, :, :, 1] += (high * wave * (1.37 + 2.3 * np.sin(i * 2.2)))[:, :, None]
        groups[:, :, :, 0] += (high * wave * (1.4 + 1.4 * np.cos(i * 6.1 + t * 5.2)))[
            :, :, None
        ]
        bob, faces = meshes["bob"]
        from meshutil import vertex_normals

        skin = {
            "POSITION": bob * 0.001,
            "indices": faces,
            "NORMAL": vertex_normals(bob, faces),
        }
        guided = (t > 0.03) & (t < 0.97) & (y > 1507.0)
        groups[:] = fit(skin, groups, guided, 0.42 + 1.3 * wave, 3.25)
        # Avoid the parallel, ruler-straight strands crossing the ear.
        # The loose tips sweep past the cheekbone towards the jaw.
        t = np.linspace(0.0, 1.0, 28)[None, :]
        i = np.arange(6)[:, None]
        flow = ease((t - 0.05) / 0.95)
        swing = np.sin(np.pi * t)
        span = 0.59 * np.cos(i * 1.49) + 0.48 * np.sin(i * 2.1)
        delta = np.zeros_like(loose.mean(2))
        delta[:, :, 0] = d * (swing * (1.37 + 1.3 * span) + flow * (-3.5 + 1.4 * span))
        delta[:, :, 1] = -flow * (5.0 + k * 13.0 + (5.0 + k * 3.0) * span)
        delta[:, :, 2] = swing * (2.7 * span + 2.7 * k) - flow * (
            1.7 + 7.8 * k + 5.2 * span
        )
        loose += delta[:, :, None, :]
        loose += ((1.33 + 0.69 * span) * swing)[:, :, None, None] * (
            loose - loose.mean(2, keepdims=True)
        )
        # A strand thinner than a pixel breaks into dots at the size
        # of the selection portraits. Group the tips into two distinct
        # curls which fall along the outer edge of the larger temple lock.
        if k == 1:
            mid = loose.mean(2)
            cross = loose - mid[:, :, None, :]
            yi = mid[:, :, 1]
            guide = np.interp(
                yi,
                [1493, 1508, 1533, 1551, 1566, 1585, 1609],
                [-36, -42, -46, -48, -55, -69, -82],
            )
            tail = ease((t - 0.11) / 0.39)
            phi = np.array([-1.6, -4.2, 1.35, 0.43, -2.6, 2.72])[:, None]
            mid[:, :, 2] += 0.83 * tail * (guide + phi - mid[:, :, 2])
            mid[:, :, 0] += tail * (0.74 + 1.27 * span)
            size = np.linalg.norm(cross, axis=3).max(2)
            width = tail * ease((1.0 - t) / 0.35) * (0.34 + 0.21 * np.cos(i * 1.83))
            cross *= 1.0 + (width / np.maximum(size, 0.04))[:, :, None, None]
            loose[:] = mid[:, :, None, :] + cross
        anchor(groups, meshes["bob"])
        anchor(loose, meshes["bob"])
    roots = v[6384:].reshape(86, 4, 4, 3)
    anchor(roots, meshes["head"])
    reshape(p, v, 0.34)
    from portrait.check_xu import roots as verify_roots

    verify_roots(actor)
    neckline(actor)


def domains(actor):
    groups = []
    flags = {}
    for name, p, m, *_ in pieces(actor):
        k = p["material"]
        if k != "Skin":
            continue
        lut = flags.setdefault(k, np.zeros(len(p["POSITION"]), np.int8))
        if name == "head":
            lut[m] = 1
        if name == "bob":
            lut[m] = 2
        if name.startswith("sweep"):
            lut[m] = 3
    for p in actor.parts:
        groups.append(flags.get(p["material"], np.zeros(len(p["POSITION"]), np.int8)))
    return np.concatenate(groups)


def pigments(points, n, base, delta, stage, domain):
    x, y, z = points.T
    r = abs(x + 2.0)
    body = base + delta
    # A diffuse occlusion field for the overlap at the temple. Do not
    # duplicate strands over the forehead or on the unobserved cheek.
    side = ease((r - 42.0) / 23.0) * (domain == 1)
    plane = band(y, 1455.0, 1598.0, 26.0) * band(z, -95.0, 32.0, 24.0) * side
    arc = z + 10.0 - 0.13 * (y - 1554.0)
    ring = np.hypot(arc / 15.0, (y - 1556.0) / 24.3)
    ear = ease((1.23 - ring) / 0.36) * side
    no_view = ease((x - 41.0) / 19.0) * ease((n[:, 2] + 0.68) / 0.25)
    neutral = (
        np.array([156.0, 120.0, 109.0])
        + (
            16.0 * bell(z, -71.0, 25) * bell(y, 1548.0, 24)
            - 19.0 * bell(y, 1482.0, 23.0)
            - 22.0 * bell(z, -4.0, 25)
            - 14.0 * ease((y - 1535.0) / 25)
            + 7.0 * n[:, 1]
        )[:, None]
    )
    outer = plane * no_view * (1.0 - ear)
    body += (0.83 * outer)[:, None] * (neutral - body)
    # A dark lock seen against a light cheek is a partial pixel. Avoid
    # amplifying those alternating occlusions in the underlying skin.
    near = (
        plane
        * ease((-x - 47.0) / 14.0)
        * band(z, -74.0, -21.0, 14.0)
        * band(y, 1490.0, 1584.0, 23.0)
    )
    outlier = ease((np.abs(body - neutral).max(axis=1) - 18.0) / 29.0)
    body += (near * (0.29 + 0.62 * outlier))[:, None] * (neutral - body)
    # Continue beneath the far ear lobe into the submandibular plane.
    corner = (
        band(y, 1460.0, 1548.0, 25.0)
        * band(z, -90.0, -6.0, 26.0)
        * ease((x - 28.0) / 25.0)
    )
    corner *= ease((n[:, 2] + 0.75) / 0.29) * ease((n[:, 0] - 0.15) / 0.56)
    body += (0.62 * corner)[:, None] * (neutral - body)
    cavity = bell(arc, -1.0, 6.5) * bell(y, 1556.0, 9.0)
    flesh = (
        np.array([128.0, 91.0, 83.0])
        + (
            42.0 * bell(ring, 0.79, 0.166)
            - 19.0 * bell(ring, 0.51, 0.081)
            - 40.0 * cavity
            + 13.0 * bell(arc, 4.0, 3.0) * bell(y, 1569.0, 10)
            - 23.0 * ease((y - 1556.0) / 19)
        )[:, None]
    )
    body += (ear * np.where(x < 0, 0.30 / (1 + stage), 0.42))[:, None] * (flesh - body)
    # The short lock behind her ear catches less light than the
    # outside of the bob. Use the same growth direction down to the tip.
    fall = y - 1571.0 - 0.45 * (-z - 34)
    overlap = side * ease((fall + 19.0) / 30) * band(z, -85.0, 10.0, 19.0)
    under = np.where(x < 0.0, 0.69, 0.25) * overlap
    tone = np.array([36.0, 27.0, 25.0]) + (4.0 * np.sin(0.45 * z + 0.23 * y))[:, None]
    body += (under / (1 + stage * 0.96))[:, None] * (tone - body)
    lock = (domain == 2) | (domain == 3)
    # Flow follows the bob from the asymmetric part, turning in at
    # the jaw. Use different frequencies at the crown and on the sides.
    radial = np.maximum(1.0, np.hypot(x + 9.0, z + 3.0))
    theta = np.arctan2((x + 9.0) / 1.03, -z - 3.0)
    alpha = theta + 0.10 * np.sin(0.03 * y + 0.43 * theta) * ease((1654.0 - y) / 62.0)
    alpha += 0.00048 * ease((1555.0 - y) / 42.0) * (1555.0 - y) * np.sin(theta * 2.0)
    v = alpha * (1.0 + 0.035 * np.sin(0.035 * y))
    fibre = (
        2.46 * np.sin(88.0 * v + 0.31 * np.sin(0.121 * y))
        + 2.1 * np.sin(37.0 * v + 2.0 * np.sin(16.0 * v))
        + 1.32 * np.sin(214.0 * v + 0.041 * y)
        + 2.7 * np.cos(20.0 * v)
    )
    spec = bell(y, 1667.0, 25) * ease((y - 1615.0) / 51)
    gleam = (5.35 + 2.08 * np.sin(13.0 * alpha) + 1.8 * np.sin(41.0 * v)) * spec
    gleam += 3.47 * bell(y, 1592.0, 39.0) * ease((z + 80.0) / 72.0)
    natural = (
        np.array([31.0, 23.0, 22.0]) + (gleam + fibre * ease(radial / 26.0))[:, None]
    )
    natural += spec[:, None] * np.array([3.0, 6.0, 11.0])
    blend = lock * (0.12 + 0.31 * ease((body[:, 0] - 55.0) / 39)) / (1.0 + stage)
    body += blend[:, None] * (natural - body)
    body += (
        (0.68 * gleam + 0.49 * fibre * ease(radial / 18)) * lock / (1.0 + stage * 2.3)
    )[:, None]
    body += (
        (domain == 3)
        * ease((1591.0 - y) / 40.0)
        * ease((-x + 5) / 32.0)
        / (1.0 + stage * 3.0)
    )[:, None] * np.array([13.0, 8.0, 6.0])
    return body - base


def neckline(a):
    """Follow the knit, shirt and headphones together round her shoulders."""
    from finish_mesh import deform

    def lift(points):
        x, y, z = (points * 1000.0).T
        section = band(y, 1184.0, 1486.0, 71.0) * ease((230.0 - abs(x)) / 63.0)
        bridge = ease((y - 1308) / 56.0) * ease((-z + 17.0) / 88.0)
        back = ease((z + 38) / 71.0)
        q = points.copy()
        depth = (7.2 * bridge - 1.55 * back) * section
        q[:, 2] += depth * 0.001
        slope = ease((abs(x) - 63.0) / 110.0) * ease((y - 1220) / 126.0)
        rise = 9.7 * back * bell(y, 1373.0, 85.0) - 8.2 * bridge
        q[:, 1] += (section * rise - 8.8 * slope * band(y, 1160, 1472, 53.0)) * 0.001
        return q

    for part in a.parts:
        if part["material"] in ("Skin", "R04_casualsuit", "R04_Headphones"):
            deform(part, lift)


def glints(a, base, change, stage):
    # Warm reflected light for the fine flyaways. Do not print the cheek
    # behind a lock onto the repeating, very small fibre weave.
    if a.role == "xu":
        return (
            np.array([12.0, 9.0, 8.0]) + 0.10 * change if stage == 0 else 0.13 * change
        )
    return change
