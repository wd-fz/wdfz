"""Comb existing skinned guide strips. Keep the buried roots and UV layout."""

from io import BytesIO

import numpy as np
from PIL import Image

from atelier.core import reshape
from finish_mesh import bell, ease, unit


def comb(actor):
    p = actor.by_name("CombedLocks")
    role = actor.role
    center = {"lin": (-4, 1616, -32), "shen": (-5, 1608, -31), "qiao": (0, 1604, -16)}[
        role
    ]
    strips = p["POSITION"].astype(float).reshape(-1, 13, 3, 3) * 1000
    axis = strips.mean(2)
    x, y, z = axis.transpose(2, 0, 1)
    count = len(axis)
    t = np.linspace(0.0, 1.0, 13)[None, :]
    radial = unit(axis - center)
    radial[:, :, 1] *= 0.77
    side = np.sign(x - center[0])
    r = abs(x - center[0])
    rng = np.random.default_rng(7712)
    # Paired guide arcs with a few wisps outside the envelope. A short
    # and a long lock must not end along the same straight hairline.
    phase = rng.uniform(0.0, np.pi * 2, (count, 1))
    variance = rng.normal(0, 0.67, (count, 1)).clip(-1, 1)
    fly = np.where(rng.random((count, 1)) > 0.84, 1.0, 0.0)
    flutter = np.sin(6.3 * t + phase) * 1.37 + 0.6 * np.cos(12.5 * t + phase)
    guide = np.sin(np.pi * t) ** 0.8
    lift = guide * (1.5 + variance + 3.7 * fly + 0.85 * flutter)
    front = ease((-z - 62) / 62)
    temple = ease((r - 50) / 25) * ease((y - 1570) / 36)
    group = bell(y, 1655, 50)
    if role == "lin":
        lift += front * group * (2.5 + 1.6 * variance) * guide
        lift += temple * (1.7 + fly) * guide
        shift = radial * lift[:, :, None]
        shift[:, :, 0] += guide * (1.25 * flutter + front * (1.6 + 1.5 * variance))
        shift[:, :, 1] -= (
            ease(t)
            * group
            * ((4.8 + 6.1 * variance) * front + (6.8 + 4.8 * variance) * temple)
        )
        shift[:, :, 2] -= front * group * ease(t) * (3.5 + 4.1 * variance)
        shift[:, :, 2] += temple * ease(t) * (6.9 + 4.5 * variance)
        # The part sits off-centre. Draw the lower ends down and across
        # the forehead rather than copying a horizontal curtain.
        shift[:, :, 0] += ease(t) * front * group * (6.2 + 3.5 * variance)
        shift[:, :, 0] += temple * side * (1.25 * flutter + 1.6) * guide
    elif role == "shen":
        # Distinct short clumps, with low opacity through the finer
        # strand tips. Avoid dragging them onto the spectacle arms.
        room = ease((y - 1608) / 22)
        lift = (lift + 1.4 * front * group * guide) * room
        shift = radial * lift[:, :, None]
        shift[:, :, 0] += room * guide * (0.94 * flutter + variance + 1.2 * front)
        shift[:, :, 1] += room * group * (2.3 + variance * 4.2) * front * ease(t)
        shift[:, :, 2] -= room * front * group * (1.32 + variance) * ease(t)
    else:
        shift = radial * lift[:, :, None]
    moved = strips + shift[:, :, None, :]
    # Grow from the parting. The start of the leading ribbons is
    # embedded in the scalp; the next few knots arch over the vertex.
    root = axis[:, :1, :]
    if role == "shen":
        primary = (root[:, :, 1] > 1680) & (root[:, :, 2] < -80)
        fit = primary * bell(root[:, :, 0], 1, 30)
        clump = fit * bell(t, 0.265, 0.26)
        moved[:, :, :, 1] += (clump * (16.9 + 2.6 * variance))[:, :, None]
        moved[:, :, :, 2] += (fit * (24 + 3.3 * variance) * ease((0.65 - t) / 0.63))[
            :, :, None
        ]
        moved[:, :, :, 0] += (
            fit
            * (3.5 * variance + 3.2 * np.sin(7.5 * t + phase))
            * ease((0.66 - t) / 0.47)
        )[:, :, None]
        # Lead several locks across the mid-line, varying their
        # direction gently with the original root distribution.
        join = primary * bell(root[:, :, 0], 12, 16)
        moved[:, :, :, 0] -= (join * (18.0 + 7.0 * variance) * bell(t, 0.32, 0.32))[
            :, :, None
        ]
        moved[:, :, :, 1] += (join * (4.7 + 1.65 * variance) * bell(t, 0.41, 0.21))[
            :, :, None
        ]
        moved[:, :, :, 0] += (
            (strips[:, :, :, 0] - axis[:, :, 0, None]) * clump[:, :, None] * 1.48
        )
    if role == "lin":
        center = bell(root[:, :, 0], -22, 40)
        fit = center * ease((-root[:, :, 2] - 50) / 25)
        crest = fit * bell(t, 0.22, 0.26)
        moved[:, :, :, 2] += (fit * 18.6 * ease((0.61 - t) / 0.57))[:, :, None]
        moved[:, :, :, 1] += (crest * (10.1 + 2.6 * variance))[:, :, None]
        moved[:, :, :, 0] += (fit * (17.0 + variance * 7.5) * ease((0.66 - t) / 0.57))[
            :, :, None
        ]
        moved[:, :, :, 0] += (
            (strips[:, :, :, 0] - axis[:, :, 0, None]) * crest[:, :, None] * 0.95
        )
        # An airy arch around the parting. Hold the far tips above the
        # exposed forehead while extending the opposite sweep.
        idx = np.arange(count)[:, None]
        bangs = (idx < 39) * ease((t - 0.31) / 0.60)
        part = bell(idx, 18, 10)
        moved[:, :, :, 0] += (
            bangs * (6.0 + variance * 4.2) * np.tanh((15.0 - idx) / 5.0)
        )[:, :, None]
        moved[:, :, :, 1] += (bangs * (12.8 * part - 3.1 + 5.0 * variance))[:, :, None]
        moved[:, :, :, 2] += (bangs * (10.2 * part - 1.0 + 2.1 * variance))[:, :, None]
        fan = bell(idx, 4, 13) * ease((t - 0.35) / 0.44)
        moved[:, :, :, 0] += (strips[:, :, :, 0] - axis[:, :, 0, None]) * (
            0.87 * fan + 0.63 * bangs
        )[:, :, None]
        moved[:, :, :, 2] -= (fan * (3.6 + 2.6 * variance))[:, :, None]
    reshape(p, moved.reshape(-1, 3), 0.33)
    if role in ("lin", "shen"):
        # Keep existing 128x64 transparency ramp within its byte limit.
        index = actor.source(p)
        old = actor.g.image_bytes(index)
        ar = np.asarray(Image.open(BytesIO(old))).copy()
        f = np.linspace(0.0, 1.0, len(ar))
        alpha = 170 * ease(f / 0.12) * ease((1.0 - f) / 0.28)
        if role == "shen":
            alpha = 135 * ease(f / 0.085) * ease((1.0 - f) / 0.48)
        for step in (1, 3, 6, 9, 12, 18, 24):
            ar[:, :, 3] = (np.rint(alpha / step) * step).astype(np.uint8)[:, None]
            buf = BytesIO()
            Image.fromarray(ar).save(buf, format="PNG", optimize=True)
            if buf.tell() <= len(old):
                actor.changes[actor.doc["images"][index]["bufferView"]] = buf.getvalue()
                return
        raise ValueError("Hair exceeded the original ramp size")
