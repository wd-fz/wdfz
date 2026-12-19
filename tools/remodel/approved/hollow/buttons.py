"""Pressed horn buttons and their recessed thread wells on the storm coat."""

import numpy as np
from pupils.shape import unit
from wraith import insignia
from wraith.linen import grid

from . import trench

# Two circular charts sit in the cut-outs of the coat sleeve heads.
HORN = ((296.0, 249.0), (872.0, 249.0))
RADIUS = 16.0


def stud(garment, point, vertical, axis, r, count, angle, index, bone=None):
    # Cast in a local basis so the wrist and shoulder also follow the
    # garment's curved surface. Keep the disk rigid around its shank.
    up = np.asarray(vertical, float)
    forward = np.asarray(axis, float)
    frame = np.array([np.cross(forward, up), up, -forward]).T
    center, normal = insignia.seat(garment[0] @ frame, garment[1], *(point @ frame)[:2])
    pin = center @ frame.T
    n = normal @ frame.T
    i = unit(np.cross(up, n)[None, :])[0]
    j = np.cross(n, i)
    phi = np.arange(count) * (2.0 * np.pi / count) + angle
    cs = np.c_[np.cos(phi), np.sin(phi)]
    radial = cs @ np.array([i, j])
    # Rim curved over a flattened hollow. A narrow foot clears the cloth
    # even where the folded edge runs underneath the shank.
    section = [(0.49, 0.119), (0.999, 0.305), (0.91, 0.562)]
    v = np.vstack(
        [pin + r * (depth * n + width * radial) for width, depth in section] + [pin + 0.392 * r * n]
    )
    k = np.arange(count)
    f = grid(3, count)
    f = f // (count + 1) * count + f % (count + 1) % count
    t = np.vstack([f[:, ::-1], np.c_[k, (k + 1) % count, k * 0 + count] + 2 * count])
    uv = np.vstack([cs * s * RADIUS for s in [1.0, 0.925, 0.819]] + [[0.0, 0.0]])
    uv = (uv + HORN[index]) / [2048.0, 1024.0]
    if bone is None:
        joints, mass = trench.drape(pin[None, :])
    else:
        joints, mass = np.array([[bone, 0, 0, 0]]), np.array([[1.0, 0.0, 0.0, 0.0]])
    return v, t, uv, np.repeat(joints, len(v), axis=0), np.repeat(mass, len(v), axis=0)


def pieces(items):
    up = [0.0, 1.0, 0.0]
    front = [0.0, 0.0, -1.0]
    for k, y in enumerate([1314.0, 1185.0, 1054.0, 922.0]):
        yield stud(items[0], np.array([0.0, y, 0.0]), up, front, 11.53, 12, 0.51 * k, k % 2)
    for k, side in enumerate([1, -1]):
        yield stud(
            items[13 + k],
            np.array([0.0, 1013.4, -30.5]),
            up,
            [side, 0.0, 0.0],
            12.2,
            10,
            0.52 * side,
            k,
            7 + 9 * k,
        )
        yield stud(
            items[15 + k],
            np.array([144.7 * side, 0.0, -10.8]),
            [0.0, 0.0, 1.0],
            up,
            9.78,
            8,
            0.62 * side,
            1 - k,
            2,
        )
    for k, y in enumerate([1452.0, 1407.0]):
        yield stud(items[5], np.array([0.0, y, 0.0]), up, front, 5.57, 6, -0.27 * k, k, 2)
