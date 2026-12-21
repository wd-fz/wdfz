"""R03 pulled-back hair, flyaways and taper below the cheekbones."""

import numpy as np

from atelier.core import band, reshape
from finish_mesh import bell, ease, unit


def contour(x, y, z):
    r = abs(x + 1.0)
    side = np.sign(x + 1.0)
    cap = ease((y - 1638) / 46)
    outside = ease((r - 20.0) / 40)
    # The hair is swept backwards from an off-centre part. Recede
    # above the hairline while keeping a small roll at the forehead.
    dz = ease((-z - 29) / 54) * (10.7 * bell(y, 1668, 21) - 4.3 * bell(y, 1635, 17))
    dz -= ease((z + 21) / 58) * 4.3 * bell(y, 1657, 40)
    dx = -side * outside * cap * 6.3 - 2.82 * cap
    dx -= outside * bell(y, 1661, 19) * 1.7
    dx -= side * outside * (1.35 * bell(y, 1664, 23) + 0.3 * bell(y, 1648, 23))
    dy = -4.8 * cap + 1.9 * cap * bell(x, -8, 25) + 2.4 * outside * cap
    dy -= 1.14 * cap * bell(x, 37, 18) * bell(z, -73, 39)
    # The high tie and the upper plait share this motion with their
    # fine strands. Keep all of the lower length clear of the shirt.
    lift = ease((z - 62) / 21)
    dz += lift * (7.9 * bell(y, 1627, 19) - 4.1 * bell(y, 1573, 28))
    dy += lift * 4.7 * bell(y, 1622, 25)
    # Slight concavity at the tragus, tapering into a soft lobe.
    ear = ease((r - 55) / 20) * bell(z, -4, 23)
    dx -= side * (3.9 * bell(y, 1577, 19) + 2.2 * bell(y, 1553, 17)) * ear
    dy += 3.7 * ear * bell(y, 1571, 15)
    dz -= 2.6 * ear * bell(y, 1587, 22)
    dx += (
        side
        * ease((r - 28) / 29)
        * bell(y, 1567, 26)
        * (1.7 * bell(z, -60, 23) - 2.1 * bell(z, -29, 15))
    )
    # Round the transition from cheek to jaw. Hold the mouth and
    # corneas together with the surrounding skin.
    dx += (
        side
        * ease((r - 21) / 26)
        * bell(z, -62, 43)
        * (2.6 * bell(y, 1531, 23) - 1.3 * bell(y, 1559, 17))
    )
    dx += 1.3 * outside * bell(y, 1540, 23)
    dy += 4.1 * ease((-z - 39) / 33) * bell(y, 1493, 17)
    dz += 6.65 * bell(y, 1494, 14) * bell(z, -66, 34)
    dz += 8.1 * bell(y, 1491, 11) * bell(z, -91, 22)
    dz -= 2.2 * bell(y, 1563, 13) * ease((-z - 105) / 16)
    dz += 1.8 * bell(y, 1535, 9) * ease((-z - 96) / 14)
    dy += 1.6 * bell(y, 1535, 16) * ease((-z - 76) / 34)
    return dx, dy, dz


def bundles(actor):
    from portrait.plumes import STRIPS

    part = actor.by_name("CombedLocks")
    p = part["POSITION"].reshape(-1, 13, 3, 3).astype(float) * 1000
    profile = p.mean(2)
    normal = unit(profile - [0.0, 1602.0, -18.0])
    x, y, z = profile.transpose(2, 0, 1)
    count = len(y)
    t = np.linspace(0, 1, 13)[None, :]
    i = np.arange(count)[:, None]
    rng = np.random.default_rng(6031)
    fly = (rng.random((count, 1)) > 0.73) * 1.0
    phase = rng.random((count, 1)) * 2 * np.pi
    w = rng.uniform(-1.0, 1.0, (count, 1))
    scalp = ~np.isin(i, STRIPS)
    sway = np.sin(9.0 * t + phase) + 0.42 * np.sin(15.0 * t + phase + 0.2 * i)
    arch = np.sin(t * np.pi)
    lift = arch * (0.7 + 0.65 * w + 1.76 * fly + 0.99 * sway)
    # Lift narrow groups over the part without producing a straight
    # hairband or pulling the embedded roots through the skin.
    turn = bell(y, 1684, 25) * ease((-z - 18) / 30)
    lift += turn * arch * (1.3 + 2.7 * w)
    shift = normal * lift[:, :, None]
    shift[:, :, 1] += arch * (turn * (1.12 + 0.9 * w) + 1.2 * sway)
    shift[:, :, 2] -= turn * arch * (5.1 + 2.6 * sway)
    shift[:, :, 0] += arch * (sway * 1.6 + w * 1.3)
    # Loose strands along both temples reach below the ears. They
    # follow the cheek in profile while remaining clear of the jaw.
    loose = band(i, 177, 220, 7) * ease((1654 - y) / 44)
    side = np.sign(x)
    shift[:, :, 0] += (
        side
        * loose
        * (-3.2 + 1.38 * sway + 2.0 * fly + 1.25 * w - 5.5 * ease((1588 - y) / 29))
    )
    shift[:, :, 1] -= loose * ease(t) * (4 + 8 * w + 5.0 * fly)
    shift[:, :, 2] -= loose * (5.5 + 4.8 * w + 1.8 * sway)
    # The free portion of the tied hair follows its own flow.
    tail = arch * ease((z - 48) / 58) * ease((1625 - y) / 70)
    back = np.zeros_like(p)
    back[:, :, :, 0] = (tail * (0.85 * sway + 0.69 * w))[:, :, None]
    back[:, :, :, 2] = (tail * (1.5 + 0.65 * sway))[:, :, None]
    moved = p + np.where(scalp[:, :, None, None], shift[:, :, None, :], back)
    # Follow the swept part back from the temple. Some of the old
    # front guides stopped inside the dome, leaving a glossy strip.
    knot = np.sin(np.pi * t)
    primary = np.maximum(bell(i, 222, 8), bell(i, 267, 9))
    leading = primary * knot
    moved[:, :, :, 0] -= (leading * side * (12.4 + 4.3 * w))[:, :, None]
    moved[:, :, :, 2] -= (leading * (13.1 + 3.6 * w + 2.6 * sway))[:, :, None]
    moved[:, :, :, 1] += (leading * (2.4 + 1.9 * w))[:, :, None]
    spread = primary * knot * 0.79
    moved += (p - profile[:, :, None, :]) * (spread + 0.28 * loose)[:, :, None, None]
    from .guides import fit

    movable = scalp & (y > 1623) & (t > 0.03) & (t < 0.99)
    moved = fit(
        actor.by_name("Skin"),
        moved,
        movable,
        arch * (1.8 + 1.5 * w + 1.6 * fly),
        cap=4.4,
        ceiling=np.where(y > 1657.0, 4.35 + 1.23 * w + 1.31 * fly, 8.4),
    )
    reshape(part, moved.reshape(-1, 3), 0.35)

    import io

    from PIL import Image

    index = actor.source(part)
    old = actor.g.image_bytes(index)
    ar = np.array(Image.open(io.BytesIO(old)))
    # Slightly more continuous coverage at the long end of a wisp.
    alpha = ar[:, :, 3].astype(float)
    along = np.linspace(0.0, 1.0, len(ar))[:, None]
    strands = alpha.max(0)[None, :]
    fine = strands * ease(along / 0.18) * ease((1.0 - along) / 0.26)
    mix = 0.58 * alpha + 0.42 * fine
    ar[:, :, :3] = np.clip(
        ar[:, :, :3].astype(float) * [1.02, 1.05, 1.11] + [1, 2, 5], 0, 255
    ).astype(np.uint8)
    for levels in (2, 3, 5, 9, 16):
        ar[:, :, 3] = np.rint(mix / levels) * levels
        stream = io.BytesIO()
        Image.fromarray(ar).save(stream, format="PNG", optimize=True)
        if stream.tell() + 24 < len(old):
            actor.changes[actor.doc["images"][index]["bufferView"]] = stream.getvalue()
            break
    else:
        raise ValueError("hair alpha too large")


def pigments(points, n, base, change, stage):
    """Flow along the part and bun, and soften the unobserved cheek."""
    from portrait.qiao import crown_flow

    x, y, z = points.T
    body = base + change
    lateral = ease((x - 43.0) / 22) * ease((z + 70) / 27)
    # No lateral reference on this side of the ear. Suppress
    # discontinuities from the extreme edges of the frontal cameras.
    far = lateral * band(y, 1416.0, 1674.0, 29.0)
    body -= change * (far * 0.92)[:, None]
    arc = z + 11.0 - 0.12 * (y - 1574)
    radius = np.hypot(arc / 16.0, (y - 1574.0) / 25.0)
    mask = (
        band(y, 1416.0, 1611.0, 27) * band(z, -69.0, 47.0, 19.0) * ease((x - 25) / 26.0)
    )
    mask *= 0.22 + 0.78 * ease((n[:, 2] + 0.61) / 0.44)
    shade = (
        np.array([157.0, 120.0, 104.0])
        + (
            11.0 * bell(z, -65.0, 32) * bell(y, 1551, 30)
            - 20.0 * bell(y, 1491, 24) * bell(z, -31, 32)
            - 13.0 * bell(z, 4.0, 28)
            - 6.0 * bell(y, 1463.0, 35)
            + 7.0 * n[:, 1]
        )[:, None]
    )
    mask *= 1.0 - ease((y - 1545) / 36.0) * ease((z - 4.0) / 13.0)
    mask *= 1.0 - ease((1.28 - radius) / 0.56)
    body += ((0.65 if stage == 0 else 0.39) * mask)[:, None] * (shade - body)
    outer = ease((abs(x) - 40.0) / 27)
    ear = ease((1.22 - radius) / 0.27) * outer
    flesh = (
        np.array([137.0, 98.0, 83.0])
        + (
            35.0 * bell(radius, 0.8, 0.15)
            - 32.0 * bell(radius, 0.59, 0.11)
            - 49.0 * bell(arc, -2.2, 6.0) * bell(y, 1577.0, 7.0)
            + 24.0 * bell(arc, 5.5, 2.6) * bell(y, 1580.0, 12.0)
        )[:, None]
    )
    body += (ear * np.where(x > 0, 0.61, 0.29 / (1 + stage)))[:, None] * (flesh - body)

    # The tie is an axis for the dark curved locks around the nape.
    # Front fibres open up into two uneven curves at the centre part.
    _, r, phase, locks, strand = crown_flow(x, y, z)
    border = 1663.0 - 0.48 * abs(x) - 0.0064 * x * x
    d = z + 0.108 * (y - 1608)
    sweep = (x + 3.4) * (1.0 + 0.0001 * (y - 1671.0) ** 2) + 2.7 * np.sin(
        0.07 * y + 0.05 * z
    )
    curl = (
        np.sin(sweep * 2.57)
        + 0.51 * np.sin(0.66 * sweep - 0.13 * z)
        + 0.54 * np.sin(1.14 * sweep)
    )
    fibre = 3.6 * curl + 2.1 * np.cos(0.29 * sweep + 0.045 * z)
    base_mask = ease((y - border + fibre * 0.85) / 15) * ease((-z - 35) / 19)
    side_top = 1613.0 + 8.6 * bell(d, -5.0, 14) - 12.1 * bell(d, -35.0, 10)
    side_cover = ease((y - side_top + fibre) / 13) * outer * ease((z + 68.0) / 15)
    mass = np.maximum(base_mask, side_cover) * ease((y - 1570.0) / 39)
    dark = 29.0 + 4.6 * locks + 3.75 * strand + 2.6 * np.sin(5.2 * phase + 0.097 * r)
    tint = np.where(z < -41, 28.0 + fibre, dark)
    tint += 9.0 * bell(y, 1684.0, 15.0) * (0.68 + 0.45 * np.sin(phase * 17.0))
    hair = tint[:, None] + np.array([0.0, 0.25, 4.0])
    blend = mass * np.where(x > 32.0, 0.39, 0.24) / (1.0 + stage * 0.67)
    body += blend[:, None] * (hair - body)
    # Break up the solid pale band on the bun side above her ear.
    over = band(y, 1597.0, 1656.0, 20.0) * ease((z + 51) / 32) * ease((x - 39.0) / 20)
    body += 0.55 * over[:, None] * (hair - body)
    return body - base
