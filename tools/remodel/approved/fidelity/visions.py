"""Relief, weathering and silhouettes for the seven unlit stage props."""

import numpy as np
from finish_mesh import bell, deform, ease


def sculpt(p, role):
    x, y, z = p.T
    out = p.copy()
    if role == "bell":
        # Flared lip and a slight waist under the top fillet. The crown,
        # mounting eye, axle and clapper pivots stay in their original rig.
        swell = 0.029 * bell(y, 1530, 59) - 0.025 * bell(y, 2090, 137)
        out[:, [0, 2]] *= (1 + swell)[:, None]
    elif role == "lantern":
        # The folded paper recedes above and below the bamboo frame. Hang
        # the five silk threads in a very slight draught under the finial.
        a = np.arctan2(z, x)
        paper = ease((y - 2184) / 48) * ease((2624 - y) / 53)
        out[:, [0, 2]] *= (
            1 + 0.038 * paper * np.cos(6 * a + 0.44) - 0.054 * bell(y, 2548, 53) * paper
        )[:, None]
        out[:, 0] += ease((2072 - y) / 182) * (15 + 3.7 * np.sin(z * 0.064))
        out[:, 2] -= ease((2072 - y) / 173) * (11 - 4.8 * np.cos(x * 0.123))
    elif role == "hand":
        # Offset the distal joints along each individual digit, including
        # the small nail shells. Retain the palm root used by the floor gap.
        reach = ease((z - 141) / 158)
        fingers = np.clip((x + 75) / 150, 0, 1)
        out[:, 0] += reach * (x * 0.12 + 5 * np.sin(fingers * 6))
        out[:, 1] += reach * np.interp(fingers, [0, 0.333, 0.666, 1], [13, 5, -5, -21])
        out[:, 2] -= reach * np.interp(fingers, [0, 0.333, 0.666, 1], [1, -2, 10, 32])
        out[:, 1] += 10 * bell(z, -84, 83) * ease((y + 6) / 51)
    elif role == "head":
        jaw = ease((1 - y) / 116) * ease((y + 142) / 39)
        out[:, 0] *= 1.0 - 0.137 * jaw
        out[:, 2] += ease((z - 52) / 49) * (
            8.25 * bell(x, 0, 23) * bell(y, -9, 26)
            + 5.39 * bell(abs(x), 55, 27) * bell(y, -13, 29)
            - 2.4 * bell(y, 17, 16)
        )
        out[:, 1] += 0.06 * x * ease((z - 67) / 28) * bell(y, 31, 39)
    elif role == "neckhead":
        out[:, 0] *= 1.0 - 0.164 * ease((4 - y) / 181)
        out[:, 2] += ease((z - 47) / 84) * (
            14 * bell(y, -51, 56) * bell(x, 0, 47)
            + 9 * bell(y, -134, 65)
            - 6 * bell(y, 37, 28)
        )
        out[:, 1] -= 0.077 * x * ease((z - 84) / 86) * bell(y, 36, 67)
    elif role == "bigface":
        chin = ease((1588 - y) / 527)
        out[:, 0] *= 1.0 - 0.164 * chin
        out[:, 2] *= 1.14 + 0.18 * ease((1580 - y) / 374)
        out[:, 2] += ease((z - 32) / 50) * (
            14 * bell(abs(x), 321, 133) * bell(y, 1732, 172)
            + 18 * bell(x, 0, 74) * bell(y, 1750, 156)
            - 6 * bell(y, 1956, 91)
        )
        out[:, 1] += ease(z / 76) * bell(y, 1998, 121) * 0.038 * x
    elif role == "smile":
        # The cut extracts the black eyes and grin plus all white teeth.
        # Limit the new curvature to the rear of the ceramic shell.
        rear = ease((-z - 2) / 117)
        out[:, 2] -= 52 * rear
        out[:, 0] *= 1.0 - 0.094 * rear * ease((1610 - y) / 454)
    return out


def expression(p):
    x, y, z = p["POSITION"].T
    return ((z > 0.127) & (y < 1.726) & (abs(x) < 0.39)) | (p["COLOR_0"][:, 0] <= 0.05)


def apply(a):
    (p,) = a.parts
    role = a.role
    if role == "smile":
        keep = expression(p)
        before = {k: p[k][keep].copy() for k in ("POSITION", "NORMAL", "COLOR_0")}
    if role in ("bigface", "smile"):
        # The original chin was a complete ellipsoid passing right through
        # the mask. Thin its hidden half only and seat the cheek highlights
        # below the ceramic. Neither part supplies the cut's expression.
        assert len(p["POSITION"]) == (430 if role == "bigface" else 1017)

        def press(b):
            q = b.copy()
            q[:, 2] += np.maximum(0.0, 0.012 - b[:, 2]) * 0.78
            return q

        chin = {k: p[k][112:204] for k in ("POSITION", "NORMAL")}
        chin["material"] = p["material"]
        assert np.ptp(chin["POSITION"][:, 1]) > 0.39
        deform(chin, press)
        for start in (230, 284):
            cheek = p["POSITION"][start : start + 28]
            assert 0.085 < cheek[:, 2].max() < 0.091
            cheek[:, 2] -= 0.021
    deform(p, lambda v: sculpt(v * 1000.0, role) * 0.001)
    c = p["COLOR_0"][:, :3].astype(float)
    x, y, z = p["POSITION"].astype(float).T * 1000.0
    _nx, ny, nz = p["NORMAL"].T
    if role == "bell":
        a0 = np.arctan2(x, z)
        bronze = ease((np.hypot(x, z) - 302) / 157) * ease((2501 - y) / 64)
        oxide = (0.5 + 0.5 * np.sin(3 * a0 + 0.0023 * y + 1.2 * np.cos(a0 * 11))) ** 3
        rings = sum(bell(y, i, 16) for i in (1720, 2000, 2300))
        c *= (
            1.0 - 0.22 * bronze + 0.23 * rings + 0.26 * bell(y, 1482, 13) + 0.109 * ny
        )[:, None]
        c *= 1.0 + (bronze * oxide)[:, None] * [-0.35, -0.12, 0.31]
    elif role == "lantern":
        angle = np.arctan2(z, x)
        glaze = ease((y - 2190) / 71) * ease((2632 - y) / 96)
        ribs = 0.5 + 0.5 * np.cos(6 * angle + 0.44)
        c *= (0.76 + glaze * (0.71 - 0.32 * ribs) + 0.123 * ny)[:, None] * [
            1.02,
            0.861,
            0.65,
        ]
    elif role == "hand":
        tips = ease((z - 219) / 99)
        tendons = (0.5 + 0.5 * np.cos((x - z * 0.073) * 0.126)) * bell(z, 86, 107)
        c *= (0.96 + 0.106 * ny - 0.207 * tips - 0.139 * tendons)[:, None]
        c *= np.array([0.932, 0.943, 0.972]) + tips[:, None] * [0.083, -0.28, -0.21]
    elif role in ("head", "neckhead"):
        size = 1.0 if role == "head" else 1.84
        cheeks = bell(y / size, -13, 26) * bell(abs(x / size), 48, 23)
        socket = bell(y / size, 25, 28) * bell(abs(x / size), 44, 24)
        c *= (0.84 + 0.13 * ny + 0.148 * cheeks - 0.41 * socket - 0.102 * ease(-nz))[
            :, None
        ]
        if role == "neckhead":
            c *= np.array([0.86, 0.82, 0.90]) + ease((y + 39) / 61)[:, None] * [
                0.082,
                0.06,
                0.117,
            ]
        else:
            c *= [0.938, 0.97, 0.966]
    else:
        d = y - (1780 if role == "bigface" else 1720)
        s = abs(x)
        hollow = bell(s, 244, 173) * bell(d, 212, 123)
        run = bell(s + 0.085 * d, 247, 47) * bell(d, 103, 183)
        edge = ease((s - 225) / 231) + 0.58 * ease((-d - 321) / 331)
        face = (
            0.968
            - 0.114 * edge
            - (0.393 * hollow + 0.216 * run) * ease(z / 55)
            + 0.087 * ny
        )
        pigment = c * face[:, None] * [0.963, 0.979, 1.013]
        # Avoid stamping a second pair of sockets on the unpainted back.
        rear = ease((-z - 2) / 75)[:, None]
        backing = [0.653, 0.622, 0.55] if role == "bigface" else [0.715, 0.692, 0.64]
        pigment = pigment * (1 - rear) + backing * rear * (0.89 + 0.113 * ny[:, None])
        if role == "smile":
            c[~keep] = np.maximum(0.063, pigment[~keep])
        else:
            c = pigment
    p["COLOR_0"][:, :3] = np.clip(c, 0, 1)
    if role == "smile":
        assert np.array_equal(expression(p), keep)
        for name, original in before.items():
            assert np.array_equal(p[name][keep], original)
