"""R06. Recede at the part, rim the pinna and soften reflected neck colour."""

import numpy as np

from atelier.core import band, reshape
from finish_mesh import bell, ease, unit


def contour(x, y, z):
    r = abs(x)
    side = np.sign(x)
    outside = ease((r - 27.0) / 51.0)
    dx = outside * 2.7 * bell(y, 1662.0, 14.0)
    dx += side * outside * (2.26 * bell(y, 1669.0, 26.0) - 4.1 * bell(y, 1722.0, 27.0))
    dy = 0.94 * bell(y, 1694.0, 29.0) * outside
    front = ease((-z - 42.0) / 54.0)
    dz = -5.9 * front * bell(y, 1671.0, 16.0)
    # The skin, bridge, thin metal frame and glass all follow the
    # same displacement. End the pinna edit below the frame.
    ear = ease((r - 53.0) / 27.0) * bell(z, -7.0, 29.0) * band(y, 1543.0, 1611.0, 17.0)
    dx += outside * (2.1 * bell(y, 1580.0, 26.0) - 1.7 * bell(y, 1535.0, 19.0))
    dx += side * ear * (3.4 * bell(y, 1587.0, 19.0) - 0.42)
    dx -= 1.6 * outside * bell(y, 1587.0, 31.0) * bell(z, -9.0, 41.0)
    dx += 1.4 * outside * bell(y, 1534.0, 18.0) * bell(z, -64.0, 47.0)
    dy += ear * (1579.0 - y) * 0.17
    dz += 1.65 * ear
    dx += side * outside * bell(y, 1535.0, 23.0) * 1.85 * bell(z, -63.0, 48.0)
    dy -= 1.2 * bell(y, 1516.0, 14.0) * front
    dz -= 4.4 * bell(y, 1517.0, 17.0) * front
    dz -= 1.77 * bell(y, 1581.0, 10.0) * ease((-z - 86.0) / 39.0)
    # Taper the jaw below the lobe and place the roll of the ear
    # a little to the left on the asymmetrical cheek line.
    jaw = bell(y, 1540.0, 24.0) * ease((r - 30.0) / 31.0)
    dx += jaw * (0.89 - 2.83 * side)
    dx += 1.69 * ear * bell(y, 1583.0, 22.0)
    # Retain the 40 welded points on the standing collar.
    pin = ease((y - 1502.0) / 20.0)
    # The painted scalp has a very thin clearance at the temple.
    # Use a common affine map there to keep the layered surfaces apart.
    crown = ease((y - 1590) / 41.0)
    dx *= 1.0 - crown
    dy *= 1.0 - crown
    dz += crown * (-0.009 * (z + 23.0) - 0.041 * (y - 1648.0) - dz)
    return dx * pin, dy * pin, dz * pin


def locks(a):
    from .pinna import polish

    skin = a.by_name("Skin")
    polish(skin, 0.0, 1612.0, -6.0, 0.88, 0.72)
    hair = a.by_name("R06_CombedHair")
    p = hair["POSITION"].astype(float).reshape(701, 15, 2, 3) * 1000
    mid = p.mean(2)
    x, y, z = mid.transpose(2, 0, 1)
    i = np.arange(len(mid))[:, None]
    t = np.linspace(0.0, 1.0, 15)[None, :]
    # The first two spans are the anchor checks used in the
    # classroom. Add volume to the long comb-over on the front only.
    anchor = ease((t - 0.144) / 0.28)
    arch = np.sin(np.pi * t) * anchor
    cap = ease((y - 1635.0) / 38.0)
    high = ease((y - 1663.0) / 38.0)
    radial = unit(mid - [0.0, 1623.0, -9.0])
    clump = np.cos(i * 0.39 + 1.1 * t)
    fly = np.cos(i * 2.61 + 5.32 * t)
    layer = cap * arch * (0.30 + 0.22 * clump + 0.12 * fly)
    lift = high * arch * ease((-z + 22.0) / 84.0)
    offset = radial * layer[:, :, None]
    offset[:, :, 0] += lift * (0.36 * clump + 0.22 * fly)
    offset[:, :, 1] += lift * (0.18 + 0.23 * clump + 0.12 * fly)
    offset[:, :, 2] -= lift * (1.28 + 0.73 * fly)
    # Weak clearance as the back of the comb turns under the occiput.
    # Follow the arc towards the neck instead of pinning the last knot.
    nape = ease((z - 7.0) / 30.0) * ease((1653.0 - y) / 72.0) * anchor
    neck = unit(np.stack([x, 0.18 * (y - 1561.0), z + 11.0], axis=2))
    offset += neck * (0.84 * nape)[:, :, None]
    ridge = bell(i, 86.0, 1.4) * ease((t - 0.56) / 0.27)
    offset += radial * (1.02 * ridge)[:, :, None]
    low = bell(i, 650.0, 0.57) * bell(t, 2.5 / 14.0, 0.107) * ease((t - 0.07) / 0.069)
    offset += neck * (0.64 * low)[:, :, None]
    p += offset[:, :, None, :]
    reshape(hair, p.reshape(-1, 3), 0.43)


def slacks(actor):
    from finish_mesh import deform

    def shift(p):
        x, y, z = (p * 1000.0).T
        crease = band(y, 192.0, 755.0, 76.0)
        side = np.sign(x)
        inner = ease((118.0 - abs(x)) / 70.0)
        left = ease((-x + 23.0) / 44.0)
        knee = bell(y, 397.0, 147.0)
        top = bell(y, 611.0, 159.0)
        dx = (4.7 * knee + 5.65 * top) * left * inner
        dx += side * (1.0 - inner) * (2.1 * knee + 4.65 * top + 2.9 * (1.0 - left))
        dx += inner * (1.0 - left) * (3.3 * knee - 3.1 * top)
        dz = 3.68 * knee + 1.54 * top + 2.46 * ease((-z - 20.0) / 73.0)
        moved = p.copy()
        moved[:, 0] += crease * dx * 0.001
        moved[:, 2] += crease * dz * 0.001
        return moved

    deform(actor.parts[2], shift)


def skin_tone(points, n, base, adjust, stage, face):
    """Retain the temple, glasses shadow and helix independently."""
    x, y, z = points.T
    r = abs(x)
    delta = y - 1584.0
    hinge = z + 8.0 - 0.10 * delta
    radius = np.hypot(delta / 24.0, hinge / 15.0)
    near = ease((r - 27.0) / 30.0)
    outer = band(y, 1460.0, 1634.0, 35.0) * near * band(z, -91.0, 63.0, 26.0) * face
    outer *= ease((n[:, 2] + 0.74) / 0.42)
    ear = ease((1.33 - radius) / 0.42) * outer * ease((r - 53.0) / 15.0)
    neck = face * band(y, 1411.0, 1569.0, 44.0) * ease((r - 8.0) / 33.0)
    angle = ease((n[:, 2] + 0.89) / 0.34) * ease((n[:, 0] * np.sign(x) - 0.12) / 0.59)
    field = np.maximum(outer, neck * angle)
    # Fit the bridge of colour from the masseter to the nape, avoiding
    # a hard edge wherever the silhouette of the spectacles ends.
    plane = bell(z, -56.0, 36.0) * bell(y, 1563.0, 27.0)
    glint = 21.0 * plane + 6.0 * n[:, 1] + 3.8 * bell(y, 1586.0, 21.0)
    glint -= 16.0 * bell(y, 1511.0, 21.0) * bell(z, -49.0, 39.0) + 10.0 * bell(
        z, 9.0, 27.0
    )
    glint += 6.2 * bell(y, 1492.0, 26.0) * bell(z, -15.0, 29.0)
    glint -= 19.0 * ease((y - 1597.0) / 21.0)
    tone = np.array([141.0, 112.0, 100.0]) + glint[:, None]
    body = base + adjust
    outlier = ease((abs(body - tone).max(1) - 18.0) / 24.0)
    factor = np.where(x > 0.5, 0.57 + 0.36 * outlier, 0.22 + 0.61 * outlier)
    fade = field * (1.0 - ear) * factor
    body += fade[:, None] * (tone - body)
    ridge = 35.0 * bell(radius, 0.79, 0.135) + 15.0 * bell(hinge, 4.0, 3) * bell(
        delta, 6.0, 11.0
    )
    cavity = 46.0 * bell(hinge, -1.5, 7.0) * bell(delta, 4.0, 9.0) + 15.0 * bell(
        radius, 0.54, 0.15
    )
    rim = np.array([142.0, 103.0, 91.0]) + (ridge - cavity + 7.0 * n[:, 1])[:, None]
    body += (ear * np.where(x > 0.0, 0.5, 0.36 / (1.0 + stage * 0.79)))[:, None] * (
        rim - body
    )
    # Grey sideburns above and in front of the ear follow the direction
    # of the combed hair. Leave the frame and clear lenses untouched.
    edge = 1609.0 - 19.0 * bell(z, -32.0, 10.0) + 3.0 * np.sin(0.63 * z)
    sideburn = (
        face
        * ease((r - 58.0) / 17.0)
        * ease((y - edge) / 11.0)
        * band(z, -56.0, 16.0, 14.0)
    )
    curl = 5.6 * np.sin(0.98 * y + 0.52 * z) + 3.85 * np.cos(0.32 * y + 0.13 * z)
    grey = np.array([48.0, 47.0, 51.0]) + (curl + 11.0 * bell(y, 1618.0, 19.0))[:, None]
    body += (sideburn * 0.53 / (1.0 + stage * 0.61))[:, None] * (grey - body)
    return body - base
