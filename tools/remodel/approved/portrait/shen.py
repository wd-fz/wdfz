"""R02. Preserve the eyes and mouth. Values are in bind-space millimetres."""

import numpy as np
from scipy.interpolate import PchipInterpolator

from finish_mesh import bell, ease
from meshutil import adjacency

from .landmarks import rim_distance

AXIS = -5.5


def target(v, t, p, paired):
    u = v.copy()
    x, y, z = v.T
    a = abs(x - AXIS)
    side = np.sign(x - AXIS)
    # The cheek in the approved close-up turns back above the angle of the
    # jaw. The existing fit has a hard ledge just below each cheekbone.
    cheek = ease((a - 30) / 29) * ease((-z - 6) / 47) * ease((z + 122) / 34)
    u[:, 0] -= (
        side * cheek * (4.2 * bell(y, 1551, 29) + 2.2 * bell(y, 1530, 29) + 1.4 * bell(y, 1576, 37))
    )
    u[:, 0] -= 1.1 * side * bell(y, 1541, 22) * bell(z, -80, 24) * ease((a - 46) / 12)
    u[:, 0] += 2.4 * bell(y, 1511, 21) * bell(z, -85, 44) * ease((a - 15) / 30)
    u[:, 1] += 2.4 * cheek * bell(y, 1532, 32)
    # Reduce the ridge separating the frontal and side cheek surfaces and
    # soften the faceted return of the lower jaw into the neck.
    u[:, 2] += 1.7 * bell(a, 45, 11) * bell(y, 1545, 38) * bell(z, -112, 12)
    u[:, 0] -= 2.25 * side * ease((a - 38) / 18) * bell(y, 1595, 41) * bell(z, -48, 25)
    u[:, 0] -= 1.3 * bell(y, 1540, 48) * bell(z, -31, 30)
    u[:, 2] -= 2.2 * side * bell(y, 1524, 45) * bell(z, -6, 40)
    # Slope below the columella. Remove the remaining single-vertex spike
    # without moving the nostril openings or flattening the upper lip.
    line = PchipInterpolator(
        [1540, 1547, 1551, 1554, 1555.5, 1558, 1561, 1566],
        [-129, -127.5, -127.1, -127.4, -128.3, -132.3, -135.8, -137.1],
    )
    q = line(np.clip(y, 1540, 1566)) - z
    u[:, 2] += (
        ease((y - 1540) / 6) * ease((1567 - y) / 7) * bell(a, 0, 12) * 0.5 * (q + np.sqrt(q * q + 0.45))
    )
    # Keep the helix separate from the thick temple frame. Equalize the
    # height and depth on both ears, leaving the head tilt intact.
    px, py, pz = p.T
    px = abs(px)
    pin = (
        paired
        * ease((px - 46) / 14)
        * ease((py - 1522) / 15)
        * ease((1618 - py) / 20)
        * ease((pz + 83) / 18)
        * ease((-pz - 10) / 19)
    )
    Y = py - 1566.6
    Z = pz + 47.5
    tx = 68.5 + 0.875 * (px - 69) + 0.058 * Z + 0.046 * Y
    tx -= 1.64 * bell(Y, 24, 8) * bell(px, 82, 7) + 0.87 * bell(Y, -16, 9) * bell(px, 76, 7)
    ty = 1575.6 + 0.88 * Y + 0.040 * Z + side * 0.18
    ty += bell(Y, 25, 12) * (1.91 * bell(px, 77, 5) - 1.1 * bell(px, 86, 4))
    ty += 1.12 * bell(Y, -26, 9) * bell(px, 69, 5.6)
    tz = -16.0 + Z * 1.12 - 0.096 * Y + 0.39 * side
    # Carry the ear offset into the underlying mastoid as a smooth depth
    # gradient. A hard, local ear warp folds a wall under the lobule.
    skull = (
        paired
        * ease((px - 34) / 19)
        * ease((py - 1498) / 34)
        * ease((1645 - py) / 48)
        * ease((pz + 99) / 26)
        * ease((45 - pz) / 32)
    )
    occ = PchipInterpolator(
        [-111, -94, -78, -65, -50, -31, -14, 1, 26, 57], [-99, -77, -56, -39, -19, 1, 13, 22, 41, 65]
    )
    width = (
        0.878 * px + 2.3 - 2.3 * bell(py, 1544, 21) * ease((pz + 72) / 28) - 0.11 * np.maximum(pz + 33, 0)
    )
    sy = 1575.6 + 0.952 * Y + 0.43 * side
    u += skull[:, None] * (np.c_[AXIS + side * width, sy, occ(pz)] - u)
    pin *= ease((px - 56.0) / 15.0) * ease((-pz - 17) / 16.0)
    u += pin[:, None] * (np.c_[AXIS + side * tx, ty, tz] - u)
    A = adjacency(t, len(v))
    outer = pin * ease((px - 68) / 9) * (0.18 + 0.82 * ease((abs(Y) - 11) / 11))
    for _ in range(6):
        u += 0.47 * outer[:, None] * (A @ u / A.sum(1).A - u)
    # The attachment behind the lobe narrows towards the mastoid.
    u[:, 0] -= side * 0.87 * ease((a - 41) / 19) * bell(y, 1553, 19) * bell(z, 1, 24) * (1.0 - 0.81 * pin)
    u[:, 0] -= side * 1.35 * pin * bell(Y, -24, 9)
    u[:, 0] -= 1.48 * ease((a - 25) / 22) * bell(y, 1541, 33) * bell(z, -81, 48)
    # Keep an uninterrupted plane below the cheekbone, a round mental
    # prominence and a gradual undercut at the mandibular angle.
    x, y, z = u.copy().T
    radius = abs(x - AXIS)
    jaw = ease((radius - 22.0) / 24.0) * ease((-z + 4.0) / 35.0) * (1.0 - pin)
    u[:, 0] -= side * jaw * (2.92 * bell(y, 1541.0, 27.0) + 1.44 * bell(y, 1520.0, 22.0))
    u[:, 1] -= 0.97 * bell(y, 1535.0, 10.0) * bell(z, -119.0, 16.0)
    u[:, 1] -= 1.3 * bell(y, 1504.0, 17.0) * bell(z, -105.0, 24.0)
    u[:, 2] += 2.6 * bell(y, 1490.0, 8.0) * bell(z, -90.0, 16.0)
    u[:, 2] += 1.23 * bell(y, 1497.0, 4.0) * bell(z, -114.0, 7.0) * bell(radius, 0.0, 14.0)
    u[:, 2] -= 3.9 * bell(y, 1509.0, 36.0) * ease((z + 3.0) / 49.0)
    u[:, 0] -= side * pin * bell(Y, -26.0, 8.0) * (2.6 * bell(px, 77.0, 7.0) + 0.55)
    u[:, 2] -= pin * bell(Y, -22.0, 11.0) * bell(px, 74.0, 8.0) * 1.9
    u[:, 1] -= pin * bell(Y, -21.0, 10.0) * bell(px, 73.0, 8.0) * 1.1
    u[:, 1] += pin * bell(Y, -22.0, 9.0) * ease((px - 73.0) / 5.0) * 1.6
    # Redistribute the points along the return without blurring the lips.
    w = bell(y, 1497.0, 18.0) * ease((-z - 17.0) / 64.0) * ease((1526 - y) / 14.0)
    w += 0.31 * jaw * bell(y, 1533.0, 18.0)
    w += 0.18 * pin * bell(Y, -24.0, 9.0)
    for _ in range(5):
        u += 0.35 * w[:, None] * (A @ u / A.sum(1).A - u)
    # Tuck the soft underside into the point where the lobe meets the jaw.
    lobe = pin * bell(u[:, 1], 1550.8, 5.6) * ease((abs(u[:, 0] - AXIS) - 60.0) / 9.0)
    u[:, 0] -= side * 3.55 * lobe
    u[:, 1] += 1.18 * lobe
    from .planes import centerline

    weight = ease((y - 1464.0) / 29.0) * ease((1548.0 - y) / 32.0) * ease((z + 100.0) / 27.0)
    centerline(u, t, AXIS - 0.6, 1593.0, 0.85 * weight)
    u[:, 0] += side * 1.58 * jaw * bell(y, 1523.0, 14.0) * bell(z, -43.0, 22.0)
    u[:, 1] -= 2.7 * bell(y, 1497.0, 21.0) * bell(z, -107.0, 24.0)
    from .uniform import neckline

    return neckline(u), pin


def ear_mask(p, paired, v, t):
    x, y, z = p.T
    k = np.where((abs(x) > 72) & (y > 1533) & (y < 1599) & (z < -27) & (z > -66) & paired)[0]
    return ease((14.5 - rim_distance(v, t, k)) / 8.2)


def tags(actor):
    from .landmarks import head

    v, t, b = head(actor, 1)
    from .uniform import panels

    tags = panels(actor)
    tags[b >= 0, 0] = 1.0
    return tags


def sweep(v):
    x, y, z = v.T
    a = abs(x - AXIS)
    side = np.sign(x - AXIS)
    temple = ease((a - 46) / 18) * ease((z + 92) / 37) * ease((-z - 5) / 29) * ease((1640 - y) / 43)
    front = ease((-z - 65) / 29) * ease((1671 - y) / 48)
    bar = bell(x, -47.5, 25.0)
    q = v.copy()
    q[:, 1] += 15.0 * temple
    q[:, 0] -= side * temple * 3.1
    q[:, 1] += (5.7 + 15.7 * bar + 2.18 * np.sin(0.34 * x + 0.052 * y + 0.01 * z)) * front
    q[:, 2] += (5.8 * bar - 2.75 * bell(x, 26, 27)) * front
    q[:, 0] -= side * 1.55 * ease((a - 63) / 17) * bell(y, 1655, 58)
    q[:, 2] -= 4.3 * bell(y, 1521.0, 62.0) * ease((z - 4.0) / 40.0)
    # Leave the temples fuller under the sides of the cut.
    q[:, 0] += (
        side
        * ease((a - 58) / 21)
        * bell(y, 1625.0, 30.0)
        * ease((y - 1609.0) / 14.0)
        * (1.4 - 0.82 * side)
    )
    return q


def prepare(actor, goal, faces):
    from .hair import tuck
    from .landmarks import head

    v, t, _ = head(actor, 1)
    h = sweep(v)
    # Keep the line over the glasses. At the back on the right the cutoff
    # was hovering away from the underlying occipital bone.
    x, y, z = v.T
    h[:, 0] -= 10.2 * ease((x - 2) / 51.0) * ease((z + 2.0) / 16.0) * ease((1610.0 - y) / 42.0)
    h[:, 2] -= 2.2 * bell(y, 1557.0, 37.0) * ease((x - 6.0) / 45.0) * ease((z + 1.0) / 15.0)
    tuck(h, t, goal, faces)
    return dict(shell_v=v, shell_t=t, shell_q=h, lip=0.105)


def relief(actor, h):
    from finish_mesh import deform, unit
    from meshutil import vertex_normals

    from .hair import comb
    from .landmarks import head

    part = actor.by_name("Skin")
    v, t, b = head(actor, 1)
    hair = b >= 0
    normals = vertex_normals(h, t)
    part["POSITION"][hair] = h[b[hair]] / 1000
    n = unit(0.75 * normals[b[hair]] + 0.25 * part["NORMAL"][hair])
    part["NORMAL"][hair] = n
    locks = actor.by_name("CombedLocks")
    deform(locks, lambda q: sweep(q * 1000) / 1000)
    comb(actor)


def complexion(P, src):
    from .skin import shader

    x, y, z, ear, ao, hair_mask, _, _ = P.T
    # Chart the material in the same physical pinna coordinates as R01.
    local = P.copy()
    local[:, 0] += 3.7
    local[:, 1] += 4.8
    local[:, 2] -= 8.7
    local[:, 5] = 0
    out = shader(local, src).astype(float)
    side = np.sign(x + 5.5)
    a = abs(x + 5.5)
    # Longer low, swept fringe under the shell. Side strands taper down
    # just in front of the upper helix. Blend the return over the nape.
    t = x + 0.17 * (y - 1638) + 0.035 * (z + 87)
    strand = t + 2.3 * np.sin(0.10 * x + 0.041 * y + side) + 0.68 * np.sin(0.44 * x - 0.067 * y)
    noise = np.sin(0.57 * strand) + 0.46 * np.sin(1.517 * strand + 0.01 * y) + 0.36 * np.sin(3.4 * strand)
    tip = (
        1635.0
        + 5.1 * bell(x, 6, 14)
        - 0.24 * np.maximum(0, a - 27)
        + 3.31 * noise
        + 1.43 * np.sin(strand * 4.01)
    )
    ink = ease((y - tip + 9.5) / 18.5) * ease((-z - 60) / 25)
    ink = np.maximum(ink, ease((z + 8) / 13) * ease((y - 1530.0 - 3.1 * noise) / 21))
    strands = (
        np.array([23.0, 21.0, 24.0])
        + (3.7 * noise + 1.4 * np.sin(strand * 6.3) + 2.0 * bell(y, 1639.0, 13.0))[:, None]
    )
    out += ink[:, None] * (strands - out)
    # Darker, curved temple hair merges into the top of the ear.
    curve = z - 0.0016 * (y - 1598.0) ** 2 - 0.08 * (y - 1580.0) + 0.97 * np.sin(0.16 * z + 0.03 * y)
    lines = curve + 1.22 * np.sin(0.21 * curve + 0.046 * y + side)
    locks = np.sin(1.17 * lines) + 0.42 * np.sin(3.7 * lines - 0.1 * y) + 0.31 * np.sin(6.53 * lines)
    temple = ease((a - 51.0) / 14.0) * ease((z + 90.0) / 31.0) * ease((-z - 7.0) / 22.0) * (1.0 - ear)
    edge = (
        1580.0
        + 0.089 * (z + 40.0 + 2.0 * side) ** 2
        + 2.7 * locks
        + 1.68 * np.sin(0.15 * lines + 0.6 * side)
    )
    hide = temple * ease((y - edge + 10.0) / 26.0)
    out += hide[:, None] * (np.array([21.0, 20.0, 22.0]) + 3.32 * locks[:, None] - out)
    soften = temple * ease((1589.0 - y) / 25.0) * ease((edge + 10.0 - y) / 14.0)
    tone = out[:, 0].copy()
    out += (
        0.76
        * soften[:, None]
        * ease((129.0 - tone) / 91.0)[:, None]
        * (np.array([151.0, 122.0, 110.0]) - out)
    )
    warm = ear * ease((1599.0 - y) / 8.0) * ease((-z + 1.0) / 13.0)
    out += warm[:, None] * [10.0, 5.0, 6.0]
    out[:, 0] -= 4.0 * ease((a - 32) / 16) * ease((1658 - y) / 26)
    out[:, 2] -= 3.0 * ease((a - 32) / 16) * ease((1658 - y) / 26)
    fringe = (hair_mask > 0.85) & (hair_mask < 1.5)
    # Fine directional clumps on the front of the layered fringe, where
    # the original fit transferred the forehead onto the edge of the hair.
    s = x + 0.073 * (y - 1620) + np.sin(0.071 * y + 0.114 * x) * 2.0
    s += 0.28 * z + 0.96 * np.sin(0.18 * z + 0.041 * y + 0.17 * x)
    clump = np.sin(0.68 * s) + 0.54 * np.sin(1.81 * s) + 0.38 * np.sin(3.13 * s + 0.32 * z)
    fine = (
        np.sin(4.57 * s + 0.2 * y)
        + 0.69 * np.sin(9.14 * s + 0.29 * y)
        + 0.48 * np.sin(x * 6.77 + 0.5 * z)
    )
    # Comb outwards from the part. Vary the direction at each temple.
    arc = (y - 1649.0) / 53.0
    u = x + 0.56 * np.sin(0.1 * z + 0.051 * y) + 1.72 * np.sin(0.037 * x + 0.044 * y)
    wave = (
        u
        + 0.14 * (y - 1642.0)
        - 0.0024 * (y - 1659.0) ** 2
        + 3.61 * np.sin(0.064 * x + 0.053 * y + 0.024 * z)
    )
    comb = wave + 0.9 * np.cos(0.057 * y + 0.34 * wave) + 0.24 * np.cos(1.03 * wave + arc)
    clump += 1.08 * np.sin(0.35 * comb) + 0.41 * np.sin(0.94 * comb)
    fine += np.sin(3.13 * comb) + 0.73 * np.sin(7.86 * comb + 0.25 * x)
    shade = 20.7 + 3.6 * clump + 1.57 * fine + 5.1 * bell(y, 1653, 26)
    shade += 2.2 * bell(y, 1697.0, 9.0) * bell(z, -50.0, 60.0)
    ink = np.array([0.956, 0.936, 1.036]) * shade[:, None]
    own = ease((src.mean(1) - 28) / 32)
    use = np.maximum(0.55, own)
    out[fringe] = src[fringe] + use[fringe, None] * (ink[fringe] - src[fringe])
    shirt = hair_mask > 1.5
    if shirt.any():
        from .uniform import poplin

        out[shirt] = poplin(*P[shirt, -2:].T)
    return np.clip(np.rint(out), 0, 255).astype("uint8")
