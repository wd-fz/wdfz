"""Pigment and coverage for thin strands in the two classroom portraits."""

from io import BytesIO

import numpy as np
from PIL import Image


def shade(actor, material, pigment, coverage=1.0):
    index = actor.source(actor.by_name(material))
    initial = actor.g.image_bytes(index)
    a = np.array(Image.open(BytesIO(initial)), dtype=float)
    a[:, :, :3] += pigment
    if coverage != 1.0:
        a[:, :, 3] *= coverage
    packed = BytesIO()
    Image.fromarray(a.round().clip(0, 255).astype("uint8")).save(
        packed, format="PNG", optimize=True
    )
    if packed.tell() > len(initial):
        raise ValueError("Hair texture budget exceeded: " + material)
    actor.changes[actor.doc["images"][index]["bufferView"]] = packed.getvalue()


def comb_light(actor, stops=(0, 16, 26, 31, 35, 38, 41, 43, 46)):
    """Recompute R06's dye ramp from dark roots through silver highlights.

    The old gradient blew out the tips of the long comb-over. Keep the
    original strand UVs, but compress the bright end more than the shadow.
    """
    material = actor.by_name("R06_CombedHair")
    index = actor.source(material)
    original = actor.g.image_bytes(index)
    r = np.interp(np.arange(128), np.arange(9) * 16, stops)
    ramp = np.broadcast_to(r[None, :, None] + [0, 1, 3], (8, 128, 3))
    buf = BytesIO()
    Image.fromarray(ramp.round().astype("uint8")).save(buf, format="PNG", optimize=True)
    if buf.tell() > len(original):
        raise ValueError("R06 comb gradient budget")
    actor.changes[actor.doc["images"][index]["bufferView"]] = buf.getvalue()
