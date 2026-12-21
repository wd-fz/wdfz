"""X08 ocular surface in millimetres. Eyelids have already been recontoured."""

from io import BytesIO

import numpy as np
from atelier.pigment import encode
from finish_mesh import bell, ease
from PIL import Image
from wraith.ink import raster


def study(actor):
    role = actor.role
    spec = actor.doc["images"][2]
    original = actor.g.image_bytes(2)
    rgb = np.array(Image.open(BytesIO(original)), dtype=float)
    for i in (5, 6):
        p = actor.parts[i]
        xyz = 1000.0 * (
            p["POSITION"].astype(float) + np.array(actor.doc["nodes"][i]["translation"])
        )
        left = i == 5
        cx = -41.6 if left else 29.53
        cy = {
            "mouthless": (46.5, 43.4),
            "wide": (40.8, 38.2),
            "offset": (43.45, 41.15),
        }[role][0 if left else 1]
        opaque = role == "offset" and left

        def cornea(pos, cx=cx, cy=cy, opaque=opaque):
            x, y, _ = pos.T
            u, v = x - cx, y - cy
            rad = np.hypot(u, v)
            a = np.arctan2(v, u)
            sparkle = bell(u, 1.15, 0.35) * bell(v, 2.04, 0.33)
            sparkle += 0.23 * bell(u, 1.11, 0.86) * bell(v, 1.98, 1.03)
            fibre = np.sin(37.0 * a + rad * 1.9 + 0.66 * np.cos(a * 19.0))
            fibre += 0.52 * np.sin(73.0 * a - 1.78 * rad)
            vein = (
                ease((abs(u) - 6.0) / 6.0)
                * np.sin(3.6 * v + u * 1.42 + np.sin(u * 0.63)) ** 16
            )
            sclera = np.array([63.0, 61.0, 65.0]) + vein[:, None] * [14.0, -12.0, -11.0]
            iris = (
                np.array([18.0, 17.0, 19.0])
                + (7.0 * bell(rad, 4.8, 0.8) + 3.25 * fibre)[:, None]
            )
            iris -= 10.0 * bell(rad, 6.1, 0.48)[:, None]
            pupil = ease((3.48 - rad) / 0.75)[:, None]
            iris += pupil * ([3.5, 3.1, 4.3] - iris)
            if opaque:
                smoke = bell(rad, 3.8, 1.75)
                cloudy = np.array([76.0, 65.0, 46.0]) + smoke[:, None] * [
                    12.0,
                    14.0,
                    9.0,
                ]
                cloudy += pupil * [12.0, 20.0, 36.0] + 2.13 * fibre[:, None]
                iris += (cloudy - iris) * ease((6.21 - rad) / 1.08)[:, None]
            shade = 1.0 - 0.48 * ease((abs(u) - 8.0) / 4.9)
            shade *= 1.0 - 0.42 * ease((v - 1.7) / 4.8) - 0.41 * ease((-v - 4.3) / 4.4)
            colour = sclera + (iris - sclera) * ease((7.09 - rad) / 1.17)[:, None]
            return colour * shade[:, None] + sparkle[:, None] * [75.0, 77.0, 94.0]

        layer = raster(p, xyz, rgb.shape[1], rgb.shape[0], cornea)
        use = layer.max(2) > 0.0
        rgb[use] = layer[use]
    if role == "wide":
        teeth = actor.parts[7]
        tonal = raster(
            teeth,
            1000.0 * teeth["POSITION"].astype(float),
            rgb.shape[1],
            rgb.shape[0],
            lambda points: np.tile([24.0, 22.0, 20.0], (len(points), 1)),
        )
        rgb += tonal
    buf = spec["bufferView"]
    actor.changes[buf] = encode(original, rgb)
