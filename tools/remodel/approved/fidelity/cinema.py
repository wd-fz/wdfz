"""X08 healed face, sneer and cataract on the same jaw and two eye nodes."""

import numpy as np
from atelier.core import reshape
from finish_mesh import bell, ease


def field(x, y, z, role):
    side = np.sign(x)
    a = np.abs(x)
    face = ease((-z - 26.0) / 39.0)
    center = {"mouthless": 36.6, "wide": 34.6, "offset": 38.6}[role]
    tilt = {"mouthless": 0.048, "wide": 0.173, "offset": 0.033}[role]
    center = (
        center
        - ({"mouthless": 0.55, "wide": 0.24, "offset": 1.92}[role]) * side
        + tilt * (a - 31.0)
    )
    height = y - center
    orbital = ease((29.0 - abs(a - 31.0)) / 16.3) * ease((31.0 - abs(height)) / 16.0)
    # Keep the wet rims and corneas aligned as the socket opens.
    widen = {"mouthless": 4.62, "wide": 2.88, "offset": 4.1}[role]
    lid = face * orbital
    dy = lid * widen * np.tanh(height / 5.5)
    dx = 0.062 * lid * (x - 31.0 * side)
    dz = -0.91 * bell(a, 32.0, 17.0) * orbital * face
    # The canthi lean away from the bridge. The two sockets and both
    # eyes share one field, including the narrow folds below the brow.
    outer = (
        face
        * ease((40.0 - abs(height)) / 19.0)
        * ease((y - 2.0) / 25.0)
        * ease((70.0 - a) / 22.0)
        * np.tanh(x / 19.0)
    )
    dx += 3.52 * outer
    if role == "wide":
        dy -= 3.45 * lid
    elif role == "offset":
        dy -= 1.45 * lid
    # Match the broken front tooth line and the side of the lower jaw.
    jaw = face * ease((7.0 - y) / 22.0) * ease((y + 102.0) / 42.0)
    dx += jaw * (-0.018 * x - 0.6)
    dy += jaw * (-1.0 - 0.038 * x)
    if role == "wide":
        jawline = y + 29.6 + 0.28 * (x + 6.0)
        bite = (
            face
            * ease((29.0 - abs(jawline)) / 12.0)
            * ease((54.0 - abs(x + 6.0)) / 21.0)
        )
        dx += 0.068 * (x + 6.0) * bite
        dy += bite * (1.92 * np.tanh(jawline / 7.4) - 2.46)
    return np.column_stack((dx, dy, dz))


def reach(actor):
    for i, p in enumerate(actor.parts):
        pos = p["POSITION"].astype(float) * 1000.0
        x, y, z = pos.T
        if i < 2:
            # The thumb lies out of plane. Bend its tip toward the index
            # without changing the nail-bed weights or the finger pivots.
            fingers = ease((-z - 33.0) / 89.0)
            pad = bell(z, -33.0, 27.0)
            pivot = ease((x - 26.0) / 15.0) * ease((-z - 42.0) / 42.0)
            dx = -4.61 * fingers + 0.04 * x * pad + 2.5 * pad
            dx += pivot * 1.93
            dy = pad * (3.1 + 0.031 * y)
            dy += 2.3 * bell(z, -5.0, 19.0)
            dz = 2.0 * ease((-z - 92.0) / 48.0) * ease((x - 8.0) / 21.0)
            dz += pivot * 3.5
        else:
            # Pull frayed seam and lining forward in the same sleeve frame.
            change = ease((153.0 - z) / 80.0)
            dx = 0.083 * x * change
            dy = 0.075 * y * change
            dz = -10.9 * change
        reshape(p, pos + np.column_stack((dx, dy, dz)), 0.38)


def sculpt(actor):
    from scipy.spatial.transform import Rotation

    role = actor.role
    if role == "hand":
        reach(actor)
        return
    rotate = Rotation.from_euler("YX", [0.073, 0.015])
    lift = {"mouthless": 5.5, "wide": 6.1, "offset": 3.6}[role]
    for i, p in enumerate(actor.parts):
        pos = p["POSITION"].astype(float) * 1000.0
        if i in (5, 6):
            pos += np.asarray(actor.doc["nodes"][i]["translation"]) * 1000.0
        x, y, z = pos.T
        if i in (0, 1, 5, 6) or i == 7 and role != "mouthless":
            delta = field(x, y, z, role)
            if role == "wide" and i == 7:
                delta[:, 2] += 1.9
            if role == "wide" and i == 1:
                # A flake sitting above the moving jaw on the left cheek.
                delta[:, 2] -= 0.57 * bell(x, -44.0, 13.0) * bell(y, -6.0, 16.0)
        elif i == len(actor.parts) - 1:
            # The upper lapel rolls away from the jaw.
            weight = ease((abs(x) - 42.0) / 52.0) * ease((y + 240.0) / 89.0)
            facing = ease((-z - 17.0) / 36.0) * ease((y + 216.0) / 65.0)
            seam = facing * ease((97.0 - abs(x)) / 46.0)
            delta = np.column_stack(
                (
                    weight * 0.026 * x + seam * x * 0.17,
                    weight * 27.7 + seam * 12.0,
                    -weight * 8.0 - seam * 6.9,
                )
            )
            notch = 1.0 - ease((abs(x) - 1.0) / 59.0)
            sternum = ease((-z - 2.0) / 35.0) * ease((y + 271.0) / 108.0)
            delta[:, 1] -= sternum * (notch * 24.8 - 4.6 - 1.4 * np.tanh(x / 22.0))
            delta[:, 1] += (
                ease((y + 184.0) / 49.0)
                * bell(abs(x), 57.0, 37.0)
                * 18.6
                * ease((20.0 - z) / 41.0)
            )
            delta[:, 0] += 0.11 * sternum * x * ease((102.0 - abs(x)) / 35.0)
            wedge = (
                ease((y + 179.0) / 51.0)
                * bell(abs(x), 52.0, 26.0)
                * ease((60.0 - z) / 32.0)
            )
            delta[:, 1] += 16.1 * wedge
            delta[:, 0] += 0.141 * x * wedge
            delta[:, 0] += 0.047 * x * ease((y + 132.0) / 52.0) * bell(z, 24.0, 20.0)
        else:
            delta = np.zeros_like(pos)
        if i != len(actor.parts) - 1:
            follow = ease((y + 134.0) / 65.0) if i == 0 else 1.0
            turn = rotate.apply(pos) - pos + [0.0, lift, -0.9]
            delta += turn * (follow[:, None] if i == 0 else 1.0)
        reshape(p, p["POSITION"].astype(float) * 1000.0 + delta, 0.36)


def diffuse(role, j, xyz, n, rgb, d, stage):
    lum = d.mean(1)
    shift = lum[:, None] + 0.62 * (d - lum[:, None])
    val = rgb.mean(1)
    x, y, z = xyz.T
    if role == "hand":
        strength = 0.65 if j == 0 else 0.57
        return strength * shift
    if j == 3:
        return 0.85 * shift
    if j == 4:
        # Protect the border between the cloth and the inner stair of
        # the lapel. The tie is a separate feature of the authored weave.
        shade = ease((val - 35.0) / 58.0)
        ease_in = 0.59 + 0.22 * shade + 0.18 * ease((abs(x) - 50.0) / 30.0)
        # The visible folds are cut from one strip of cotton. Broad areas
        # of grazing cloth stay cooler under the chin, including the turn.
        inset = (
            bell(abs(x), 53.0, 24.0)
            * ease((y + 163.0) / 34.0)
            * ease((12.0 - z) / 54.0)
        )
        raised = inset * ease((val - 32.0) / 52.0)
        ink = (
            ease((34.0 - abs(x)) / 24.0)
            * ease((-y - 128.0) / 21.0)
            * ease((62.0 - val) / 32.0)
        )
        close = (
            ease((y + 211.0) / 42.0)
            * ease((z + 73.0) / 27.0)
            * ease((71.0 - abs(x)) / 21.0)
        )
        lining = ease((y + 200.0) / 35.0) * ease((77.0 - abs(x)) / 18.0) * shade
        return (
            shift * ease_in[:, None]
            + lining[:, None] * [2.0, 3.0, 5.0]
            + raised[:, None] * [17.0, 18.0, 19.0]
            - close[:, None] * [2.0, 2.0, 1.0]
            - ink[:, None] * [3.0, 2.0, 1.0]
        )
    cap = (15.5 + 0.23 * val) / (1.0 + 0.13 * stage)
    rim = ease((17.0 - val) / 13.0) * ease(lum / 23.0)
    # Keep contact shadows at upper lids and the fissures on the chin.
    nasal = bell(y, 39.0, 18.0) * bell(abs(x + 6.0), 32.0, 16.0)
    limit = 1.0 - np.maximum(0.67 * rim, 0.27 * nasal)
    # The lit front sheet does not describe the reflected light behind
    # the jaw. Preserve the original neck colour and feather into the chin.
    limit *= 1.0 - 0.93 * ease((-y - 62.0) / 30.0)
    jaw = ease((18.0 - y) / 43.0)
    profile = ease((-z - 58.0) / 24.0) * ease((0.98 - abs(n[:, 0])) / 0.35)
    limit *= 1.0 - 0.94 * jaw * (1.0 - profile)
    if role == "wide":
        opening = bell(x, -4.0, 34.0) * bell(y, -36.0, 13.0)
        limit *= 1.0 - 0.54 * opening
    result = cap[:, None] * np.tanh(shift / cap[:, None]) * limit[:, None]
    if j == 0:
        hairline = 87.0 + 19.0 * bell(x, -8.0, 20.0) - abs(x + 3.0) * 0.16
        shade = ease((y - hairline + 11.0) / 14.0) * ease((-z - 41.0) / 25.0)
        # Narrow, irregular root shadows below the part.
        shade *= (
            0.86
            + 0.09 * np.sin(x * 1.21 + y * 0.55)
            + 0.05 * np.cos(2.32 * x + y * 0.51)
        )
        result -= (
            ease((val - 18.0) / 78.0)[:, None] * shade[:, None] * [27.0, 26.0, 24.0]
        )
    return result


def temples(actor):
    # An increasing function of x at each y,z keeps the layering of
    # dense wisps intact without moving their roots at the part.
    p = actor.parts[3]
    v = p["POSITION"].astype(float) * 1000.0
    x, y, z = v.T
    v[:, 0] += (
        10.8
        * np.tanh((x + 6.0) / 20.0)
        * bell(y, 38.0, 48.0)
        * ease((-z - 85.0) / 24.0)
    )
    reshape(p, v, 0.34)
    # Use the same shear for the cap and all of the roots that interleave
    # in front. The taper ends well before the knot on the back of the head.
    for p in actor.parts[2:4]:
        v = p["POSITION"].astype(float) * 1000.0
        v[:, 1] += 8.27 * np.clip((36.0 - v[:, 2]) / 126.0, 0.0, 1.0)
        reshape(p, v, 0.34)
