"""Shape the wet undercut to the skull, keeping both auricles open."""

import numpy as np
from pupils.shape import bvh, delivered, ease, normal
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter

from .linen import grid


def line(theta):
    a = np.abs(theta)
    angle = [
        0.0,
        12.0,
        23.0,
        33.0,
        43.0,
        52.0,
        60.0,
        66.0,
        70.0,
        77.0,
        84.0,
        90.0,
        96.0,
        101.0,
        108.0,
        116.0,
        127.0,
        140.0,
        157.0,
        180.0,
    ]
    low = [
        111.0,
        123.0,
        119.0,
        108.0,
        97.0,
        79.0,
        63.0,
        52.0,
        57.0,
        66.0,
        71.0,
        72.0,
        70.0,
        61.0,
        46.0,
        30.0,
        18.0,
        11.0,
        5.0,
        1.0,
    ]
    edge = PchipInterpolator(angle, low)(np.degrees(a))
    w = ease((1.22 - a) / 0.38)
    hairs = (
        2.86 * np.sin(17.0 * theta + 0.2)
        + 2.76 * np.sin(32.0 * theta - 1.2)
        + 2.0 * np.cos(8.0 * theta + 0.15)
    )
    return edge + hairs * (0.16 + 0.84 * ease(a / 0.38)) + w * 3.04 * np.sin(theta * 4.4)


def horizontal(m, angles, y):
    from mathutils import Vector

    out = np.zeros_like(y)
    for i, (phi, h) in enumerate(zip(angles.ravel(), y.ravel())):
        axis = Vector((np.sin(phi), 0.0, -np.cos(phi)))
        d = m.ray_cast(Vector((0.0, float(h), 6.0)) + axis * 170.0, -axis, 170.0)[-1]
        if d is None:
            raise ValueError(("hairline ray", i, h, phi))
        out.ravel()[i] = 170.0 - d
    return out


def undercut(v, t):
    mesh = bvh(v, t)
    theta = np.linspace(-np.pi, np.pi, 72, endpoint=False)
    u = np.arange(1, 25) / 24.0
    a, g = np.meshgrid(theta, u)
    end = line(a)
    rear = ease((-np.cos(a) - 0.05) / 0.78)
    # Sample axial rings of the actual head. Preserve extra volume over
    # the occiput so the hair clears all four bandages at the nape.
    h = 157.83 - (157.83 - end) * g**1.86
    raw = horizontal(mesh, a, h)
    r = raw
    r = gaussian_filter(r, (0.54, 0.86), mode=("nearest", "wrap"))
    curve = 1.0 - ease((g - 0.77) / 0.23)
    fringe = 6.8 * np.cos(a * 5.0 - g * 3.0) + 4.47 * np.sin(a * 8.0 + g * 4.0)
    top = ease(g / 0.48)
    y = h + curve * (17.6 + top * (0.52 * fringe - 1.55 * np.cos(16.0 * a + 5.0 * g)))
    height = 2.76 + 8.9 * curve + 1.5 * np.sin(a * 19.0 + 5.1 * g) * curve
    r += height * ease(g / 0.45)
    r = np.maximum(r, raw + 1.35 * ease((g - 0.81) / 0.18))
    r[-1] = raw[-1] + 1.38 + 1.78 * ease((np.abs(a[-1]) - 0.80) / 0.44)
    back = rear * ease((68.0 - y) / 55.0)
    nape = 72.0 + 29.0 * rear + 5.0 * np.sin(2.2 * g + 0.63)
    r += back * np.maximum(0.0, nape - r)
    side = ease((np.abs(a) - 1.33) / 0.32)
    r += 1.03 * side * top * np.sin(a * 15.0 + g * 8.0)
    xyz = np.stack([r * np.sin(a), y, 6.0 - r * np.cos(a)], axis=-1)
    xyz[:, :, 0] += 3.5 * (1.0 - top)
    return surface(xyz, u, [3.5, 175.43, 6.0])


def surface(xyz, u, pole):
    points = np.vstack(
        [np.concatenate([xyz, xyz[:, :1]], axis=1).reshape(-1, 3), pole]
    )
    uv = np.vstack(
        [np.stack(np.meshgrid(np.arange(73.0) / 72.0, u), axis=-1).reshape(-1, 2), [0.5, 0.0]]
    )
    q = grid(24, 72)[:, ::-1]
    start = np.arange(72)
    f = np.vstack([q, np.c_[start, start + 1, np.full(72, len(points) - 1)]])
    # Surface winds from crown to hem.
    if normal(points, f)[:144, 1].mean() < 0.0:
        f = f[:, ::-1]
    if normal(points, f)[-72:, 1].mean() < 0.0:
        f[-72:] = f[-72:, ::-1]
    return delivered(points), f, uv
