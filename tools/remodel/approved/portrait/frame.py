"""R02 frame, hinge and tapered earpiece in existing four-rail topology."""

import numpy as np
from scipy.interpolate import PchipInterpolator

from finish_mesh import bell, ease, unit
from meshutil import vertex_normals


def fit(actor):
    part = actor.by_name("R02Glasses")
    v = part["POSITION"].astype(float) * 1000.0
    v[:, 2] += 1.81
    for start in (0, 288):
        ring = v[start : start + 288].reshape(4, 72, 3)
        mid = ring.mean(0)
        # A subtly heavier brow bar and lighter lower rim, as in R02.
        scale = (
            1.03
            + 1.02 * ease((mid[:, 1] - 1589.0) / 15.0)
            + 0.31 * ease((abs(mid[:, 0] + 5.5) - 46.0) / 7.0)
        )
        ring[:, :, :2] = mid[None, :, :2] + scale[None, :, None] * (ring[:, :, :2] - mid[None, :, :2])
    for start, sign in ((620, 1), (732, -1)):
        arm = v[start : start + 112].reshape(4, 28, 3)
        h = arm[:, 0].mean(0)
        # Swing out at the hinge and follow the temporal plane, curving
        # down at the sulcus above the ear instead of piercing the concha.
        points = np.array(
            [
                [abs(h[0] + 5.5), h[1], h[2]],
                [58.8, 1598.8, -113.1],
                [65.9, 1603.1, -101.0],
                [68.6, 1603.7, -75.0],
                [71.7, 1603.3, -50.0],
                [74.4, 1602.8, -34.0],
                [76.0, 1601.4, -21.0],
                [76.8, 1599.7, -13.0],
                [76.6, 1598.1, -8.7],
            ]
        )
        points[:, 0] = sign * points[:, 0] - 5.5
        points[1:, 1] += 0.26 * sign
        lengths = np.r_[0, np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))]
        t = np.linspace(0.0, 1.0, 28)
        centers = PchipInterpolator(lengths / lengths[-1], points)(t)
        axis = unit(np.gradient(centers, axis=0))
        left = unit(np.cross(axis, np.array([0.0, 1.0, 0.0])))
        up = unit(np.cross(left, axis))
        w = 1.67 + 0.45 * bell(t, 0.0, 0.15) + 0.39 * ease((t - 0.76) / 0.2)
        h = 3.53 + 1.15 * bell(t, 0.023, 0.093) + 0.39 * ease((t - 0.72) / 0.23)
        h *= 1.0 - 0.42 * ease((t - 0.94) / 0.06)
        for i, (sx, sy) in enumerate([(-1, -1), (1, -1), (1, 1), (-1, 1)]):
            arm[i] = centers + 0.5 * sx * left * w[:, None] + 0.5 * sy * up * h[:, None]
    part["POSITION"][:] = v / 1000
    n = vertex_normals(v, part["indices"])
    for start in (0, 288):
        # The broad face of the dark frame carries more weight than the
        # edge. A smoothly varying normal stops isolated glints on the rim.
        ring = n[start : start + 288].reshape(4, 72, 3)
        mid = v[start : start + 288].reshape(4, 72, 3).mean(0)
        plane = unit(np.c_[(mid[:, 0] + 5.5) * 0.0055, np.zeros(72), -np.ones(72)])
        for rail in range(4):
            q = ring[rail]
            local = 0.5 * q + 0.25 * (np.roll(q, -1, axis=0) + np.roll(q, 1, axis=0))
            q[:] = unit(0.48 * local + (0.52 if rail < 2 else -0.52) * plane)
    part["NORMAL"][:] = n
