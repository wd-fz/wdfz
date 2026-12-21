"""Feather colour boundaries across the sideburns, temples, ears and nape."""

import numpy as np

from atelier.core import band
from finish_mesh import bell, ease


def harmonize(role, points, normal, base, residual):
    if role == "shen":
        return shen(points, normal, base, residual)
    x, y, z = points.T
    r = abs(x + 3)
    s = np.sign(x + 3)
    q = normal[:, 0] * s
    rgb = base + residual
    value = rgb.mean(1)
    # Gradual cheek-to-neck transition on the cheek not visible on the
    # approved sheet. Keep sockets and nostrils out of the lateral wash.
    cheek = (
        band(y, 1472, 1615, 33)
        * ease((r - 30) / 24)
        * ease((q + 0.1) / 0.65)
        * band(z, -115, 22, 22)
    )
    chin = bell(z, -45, 33) * bell(y, 1517, 22)
    warm = bell(z, -72, 24) * bell(y, 1556, 24)
    pig = (
        np.array([160.0, 121.0, 105.0])
        + (-16 * chin + 10 * warm - 10 * bell(z, -24, 19) + 6 * normal[:, 1])[:, None]
    )
    skin = cheek * ease((y - 1462) / 49) * np.where(s > 0, 0.89, 0.28)
    skin *= 1 - ease((y - 1553) / 21) * ease((z + 32) / 26)
    rgb += skin[:, None] * (pig - rgb)

    neck = band(y, 1454, 1517, 19) * ease((r - 24) / 26) * band(z, -75, 33, 28)
    neck_color = (
        np.array([145.0, 114.0, 99.0])
        + (-17 * bell(y, 1481, 23) * bell(z, -31, 31) + 5 * bell(y, 1504, 14))[:, None]
    )
    rgb += 0.53 * neck[:, None] * (neck_color - rgb)
    # Continuous auricle pigment: outer helix -> antihelix -> concha.
    # Drive it by anatomy, not a rectangular area of the source atlas.
    a = z + 22 - 0.2 * (y - 1579)
    b = y - 1579
    e = np.sqrt((a / 16) ** 2 + (b / 27) ** 2)
    ear = ease((1.44 - e) / 0.56) * ease((r - 52) / 18)
    bowl = bell(b, -1, 11) * bell(a, -3.0, 6.6)
    fold = bell(e, 0.79, 0.17)
    inner = bell(b, 8, 14) * bell(a, 3, 3.5)
    lobule = bell(b, -19, 7)
    auricle = (
        np.array([158, 114, 99])
        + (-47 * bowl + 18 * fold + 26 * inner + 17 * lobule - 7 * normal[:, 2])[
            :, None
        ]
    )
    rgb += 0.51 * ear[:, None] * (auricle - rgb)
    # The fall of the sideburn follows a curved guide, broken up into
    # fine strands instead of a hard divide between skin and scalp.
    u = z + 0.27 * (y - 1580)
    line = 1607 - 29 * bell(u, -54, 13) - 5 * bell(u, -15, 12)
    wave = u + 1.85 * np.sin(y * 0.046 + 0.02 * u) + 0.6 * np.sin(0.2 * y + 0.13 * u)
    threads = (
        2.1 * np.sin(wave * 1.8) + 2.7 * np.cos(wave * 0.95) + 1.6 * np.sin(wave * 3.05)
    )
    fringe = 1608 + 7 * bell(x, -29, 19) + 0.84 * np.maximum(0, 53 - r)
    top = (
        ease((y - line + threads + 9) / 16)
        * band(z, -101, 15, 29)
        * ease((r - 45) / 24)
    )
    bangs = (
        ease((y - fringe + threads) / 13)
        * ease((x + 13) / 33)
        * ease((-z - 119) / 24)
        * ease((1687 - y) / 18)
    )
    tint = (
        23 + threads + 2.6 * np.sin(wave * 0.34) + np.clip((value - 25) * 0.31, -5, 11)
    )
    influence = np.maximum(top, bangs) * np.where(value > 47, 0.88, 0.34)
    rgb += influence[:, None] * (tint[:, None] + [0.0, -0.5, 3.0] - rgb)
    return rgb - base


def shen(points, normal, base, residual):
    x, y, z = points.T
    mid = -5.5
    r = abs(x - mid)
    s = np.sign(x - mid)
    dz = z + 31
    height = y - 1576
    rgb = base + residual
    # Break up the oblique strip that runs from the temple down to
    # the mandibular angle. Use a shared skin curve across UV islands.
    fade = band(dz, -104, 37, 24) * band(y, 1476, 1615, 26) * ease((r - 22) / 26)
    fade *= ease((normal[:, 0] * s + 0.13) / 0.68)
    warm = bell(dz, -66, 30) * bell(y, 1554, 23)
    tone = (
        np.array([158.0, 129.0, 111.0])
        + (
            9 * warm
            - 13 * bell(dz, -15, 27)
            + 3.8 * normal[:, 1]
            - 8 * bell(y, 1510, 27)
        )[:, None]
    )
    ridge = bell(dz, -79, 20) * bell(y, 1547, 23)
    gain = np.where(x > mid, 0.70, 0.51) + 0.18 * ridge
    nape = ease((dz - 3) / 12) * ease((y - 1512) / 40)
    upper = ease((y - 1555) / 20) * ease((dz + 79) / 22)
    fade *= 1 - np.maximum(nape, upper)
    rgb += (fade * gain)[:, None] * (tone - rgb)
    line = band(dz, -60, -7, 17) * band(y, 1538, 1597, 16) * ease((r - 36) / 19)
    line *= ease((1580 + (dz + 29) * 0.2 - y) / 11)
    rgb += line[:, None] * 0.47 * (tone - rgb)
    # Rounded pinna under the arm of the frame.
    a = dz + 0.4 - 0.087 * height
    b = height + 3.5
    e = np.hypot(a / 17.5, b / 24.8)
    ear = ease((1.43 - e) / 0.6) * ease((r - 52) / 15)
    c = bell(a, -1.5, 7.5) * bell(b, -0.6, 9.4)
    target = (
        np.array([145, 102, 86])
        + (
            -36 * c
            + 21 * bell(e, 0.8, 0.18)
            + 12 * bell(b, -20, 9)
            + 12 * bell(a, 4, 4) * bell(b, 10, 10)
        )[:, None]
    )
    rgb += 0.53 * ear[:, None] * (target - rgb)
    return rgb - base


def relief(role, xyz, n, base, adjust):
    x, y, z = xyz.T
    mid, cy, cz, rx, ry = {
        "lin": (-4.0, 1581.0, -21.3, 16.9, 26.6),
        "shen": (-5.0, 1577.0, -34.0, 16.8, 26.5),
    }[role]
    r = abs(x - mid)
    outer = np.sign(x - mid) * n[:, 0]
    # The tragus sits slightly forward of the centre of the opening.
    # Use a common three-dimensional curve across the UV split.
    v = (y - cy) / ry
    u = (z - cz - 4.4 * v) / rx
    rho = np.hypot(u, v)
    helix = ease((1.26 - rho) / 0.35) * ease((r - 53) / 16)
    on_ear = helix * ease((outer + 0.8) / 1.21)
    crest = bell(rho, 0.86, 0.104)
    cleft = bell(rho, 0.588, 0.155)
    pit = bell(u, -0.19, 0.38) * bell(v, 0.05, 0.275)
    spur = bell(u, 0.30 - 0.16 * v, 0.105) * bell(v, 0.06, 0.46)
    fold = bell(v, 0.39 + 0.33 * u, 0.090) * bell(u, -0.019, 0.40)
    lobe = bell(v, -0.82, 0.28)
    hollow = bell(v, -0.98, 0.19) * bell(u, -0.2, 0.60)
    relief = (
        52 * crest
        + 25 * fold
        - 31 * cleft
        - 68 * pit
        + 21 * spur
        + 18 * lobe
        - 37 * hollow
    )
    relief += 7 * n[:, 1] - 8 * n[:, 2]
    wax = np.array([133.0, 94.0, 79.0]) + relief[:, None]
    rgb = base + adjust
    rgb += 0.53 * on_ear[:, None] * (wax - rgb)
    if role == "lin":
        # Recover the dark return on the far side of the part. Small
        # curved fibres break up the break between matte fabric and hair.
        phase = z + 0.38 * (y - cy) + 0.7 * np.sin(0.23 * z + 0.06 * y)
        t = (
            2.1 * np.sin(phase * 2.1)
            + 1.6 * np.sin(0.74 * phase)
            + 1.5 * np.sin(0.32 * phase + 0.07 * y)
        )
        band1 = band(y, 1617, 1724, 23) * band(z, -93, 65, 26) * ease((x - 41) / 28)
        tint = np.array([28.0, 26.0, 27.0]) + t[:, None]
        # Round the helix into the sideburn without tapering the
        # entire pinna to a single point at the back of the ear.
        arc = (
            band(z, -44.0, 8.0, 10.0)
            * ease((r - 56.0) / 14.0)
            * ease((y - 1588.0) / 14.0)
        )
        arc *= ease((rho - 1.01 + 0.021 * t) / 0.22)
        rgb += (arc * 0.94)[:, None] * (tint - rgb)
        tone = rgb.mean(1)
        rgb += (band1 * ease((tone - 32) / 33) * 0.67)[:, None] * (tint - rgb)
    else:
        # Hair in front of the ear rises towards the hinge, preserving
        # the skin under both temple arms.
        u = z + 0.21 * (y - 1579)
        dark = 1599.0 - 19 * bell(u, -65, 12) - 6 * bell(u, -43, 9)
        phase = 2.1 * np.sin(1.05 * u) + 2.3 * np.sin(2.0 * u + 0.24 * y)
        t = band(z, -102, -39, 18) * ease((y - dark + phase) / 8) * ease((r - 56) / 14)
        tone = np.array([26.0, 24.0, 26.0]) + phase[:, None]
        rgb += (0.75 * t)[:, None] * (tone - rgb)
    return rgb - base


def fingertips(xyz, normal, base, adjust, stage):
    x, y, z = xyz.T
    near = band(y, 620, 884, 32) * ease((np.abs(x) - 115) / 26)
    # The hand is already curved around a grip. Preserve the digital
    # creases but avoid specular-looking fingertips on the underside.
    out = base + adjust
    value = out.mean(1)
    strength = near * ease((value - 67.0) / 66.0) * ease((5.0 + z) / 29.0)
    gain = (0.35, 0.20, 0.105, 0.04)[min(3, stage)]
    out -= gain * strength[:, None] * np.maximum(0.0, out - [65.0, 48.0, 44.0])
    return out - base


def graduated(role, xyz, residual, updated, stage):
    # The head-on cameras only see a slim arc of the far temple.
    # Blend on the skin itself; the silhouette mask has a discontinuous
    # derivative which would print the edge of the cheek on the other side.
    x, y, z = xyz.T
    general = (1.0, 0.48, 0.18, 0.12)[min(stage, 3)]
    far_side = ease((x - 18) / 31) * ease((z + (111 if role == "lin" else 126)) / 42)
    guard = far_side * band(y, 1410, 1660, 31)
    mix = general + (1.0 - general) * guard
    return residual + mix[:, None] * (updated - residual)


def protect_cheek(role, xyz, normal, base, adjust):
    # A near-tangent frontal sample can hit the cheek at the depth of
    # the ear on the far side. Taper the correction over the zygoma,
    # using millimetres so the feather is independent of texel density.
    x, y, z = xyz.T
    shen = role == "shen"
    along = z + (7.0 if shen else 0.0)
    vertical = y + (8.0 if shen else 0.0)
    cheek = band(along, -111, -58, 21) * band(vertical, 1493, 1618, 28)
    cheek *= ease((x - 24) / 21) * ease((normal[:, 0] - 0.23) / 0.46)
    cut = band(along, -110, -22, 27) * band(vertical, 1475, 1637, 45)
    cut *= ease((x - 19) / 22) * ease((normal[:, 0] - 0.16) / 0.46)
    first = base + adjust * (1.0 - 0.99 * cut[:, None])
    y0 = vertical - 1565.0
    light = 9.0 * bell(y0, 12, 19) - 8.0 * bell(y0, -41, 26) + 4.0 * normal[:, 1]
    light -= 18.0 * ease((-along - 71) / 33.0)
    target = np.array([155.0, 120.0, 103.0]) + light[:, None]
    return first + 0.84 * cheek[:, None] * (target - first) - base
