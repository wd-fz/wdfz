"""Move the camera and satchel with their actual attachment hardware."""

import numpy as np

from atelier.core import reshape
from finish_mesh import bell, ease


def suspend(a, drop=20.0, depth=0.0):
    body = a.by_name("R01Camera")
    belt = a.by_name("R01Strap")
    delta = np.array([0.0, -drop, depth])
    body["POSITION"][:] += delta * 0.001
    rail = belt["POSITION"].reshape(4, 60, 3).astype(float) * 1000
    station = np.arange(60)[None, :]
    # The two lower lugs share the camera's rigid transform. Keep the
    # stitched ends exactly fixed at the shoulders.
    s = 1.0 - ease((station - 4) / 46.0)
    rail += s[:, :, None] * delta
    rail[:, :, 2] -= (
        bell(station, 22, 14)
        * ease((station - 2.0) / 9.0)
        * ease((49.0 - station) / 12.0)
        * drop
        * 0.23
    )
    reshape(belt, rail.reshape(-1, 3))


def sling(a, pose=(-13.8, -5.7, -17.4, 2.8, -1.3, 3.67), bow=2.3):
    from scipy.spatial.transform import Rotation

    from finish_mesh import deform

    bag = a.by_name("R02Bag")
    belt = a.by_name("R02Strap")
    centre = np.array([-148.486, 910.216, 138.094])
    t = np.array(pose[:3])
    rotation = Rotation.from_euler("xyz", pose[3:6], degrees=True).as_matrix()

    def move(v):
        return (v - centre) @ rotation.T + centre + t

    deform(bag, lambda v: move(v * 1000) * 0.001)
    line = belt["POSITION"].astype(float).reshape(2, 165, 3) * 1000
    station = np.arange(165)[None, :]
    lower = 1.0 - ease((station - 12.0) / 24.0)
    higher = ease((station - 114.0) / 32.0)
    v = line + (lower + higher)[:, :, None] * (move(line) - line)
    v[:, :, 0] += (
        bow
        * bell(station, 22, 11)
        * ease((station - 4) / 12)
        * ease((46.0 - station) / 14.0)
    )
    reshape(belt, v.reshape(-1, 3), 0.34)
    dye(a, bag, belt)


def dye(actor, bag, belt):
    from io import BytesIO

    from PIL import Image

    from atelier.pigment import encode

    # Dark canvas and leather. Preserve the weave, buckles and seams of
    # the existing pattern throughout motion.
    for piece, scale in ((bag, 0.69), (belt, 0.78)):
        j = actor.source(piece)
        old = actor.g.image_bytes(j)
        image = Image.open(BytesIO(old))
        rgb = np.asarray(image).astype(float)
        shade = scale + 0.10 * ease((rgb.mean(axis=2) - 115) / 62)
        tone = rgb * shade[:, :, None] + np.array([2.0, 2.0, 3.0])
        if image.format == "JPEG":
            packed = encode(old, tone)
        else:
            # Preserve the fine stitches as a common luminance change
            # across the three channels, with a single webbing dye.
            v = tone.mean(2)[:, :, None]
            for stride in (1, 2, 3, 4):
                threads = stride * np.rint(v / stride) + [11, 2, -13]
                buf = BytesIO()
                Image.fromarray(np.clip(threads, 0, 255).astype("uint8")).save(
                    buf, format="PNG", optimize=True
                )
                packed = buf.getvalue()
                if len(packed) <= len(old):
                    break
        if len(packed) > len(old):
            raise ValueError("satchel atlas exceeded its own ceiling")
        actor.changes[actor.doc["images"][j]["bufferView"]] = packed
