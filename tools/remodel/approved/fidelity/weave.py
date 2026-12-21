"""Material-specific limits for multi-pose light estimation on the night cast."""

import cv2
import numpy as np
from finish_mesh import ease


def low_frequency(name, delta):
    if name != "angled":
        return delta
    # Collar heights, eyes, torn cloth and the crack in the third
    # face cross different image rows. In this pose estimate broad
    # changes in value without transferring those boundaries.
    field = cv2.GaussianBlur(delta, (0, 0), 11.5)
    return field + 0.30 * np.clip(delta - field, -13.0, 13.0)


def fragment(role, index, xyz, normal, base, delta, stage):
    level = base.mean(1)
    lift = delta.mean(1)
    # Match cool fill and key values without importing a skin cast
    # into the uniform or the collar's frayed edge into a cheek.
    shift = lift[:, None] + 0.59 * (delta - lift[:, None])
    x, y, z = xyz.T
    fabric = 3 if role == "corridor" else 4
    strands = 2 if role == "corridor" else 3
    if index == fabric:
        top = ease((y - (830.0 if role == "sit" else 1270.0)) / 160.0)
        bright = ease((lift - 4.0) / 15.0) * ease((37.0 - level) / 20.0)
        out = 1.0 - top * (0.18 + 0.33 * bright)
        if role == "person":
            out *= 1.0 - 0.65 * top
        if role == "perimeter":
            # Cooler edge light in the photograph is external. Keep the
            # backlit side of the black track pants from turning silver.
            side = ease((np.abs(normal[:, 0]) - 0.36) / 0.53)
            out *= 1.0 - 0.92 * side
            out *= 1.0 - 0.29 * ease((lift - 3.0) / 7.0)
            out *= 1.0 - 0.5 * ease((y - 1250.0) / 151.0)
        if role == "roam":
            shade = ease((-normal[:, 2] + 0.04) / 0.76) * ease((-z + 28.0) / 110.0)
            if stage == 2:
                shift -= shade[:, None] * 0.81
        return shift * out[:, None]
    if index == strands:
        # Preserve depth between clumps and the thin rim on the hair.
        return shift * 0.54
    if index != 0:
        return shift * 0.78
    low = {
        "patroller": 1588.0,
        "roam": 1578.0,
        "corridor": 1530.0,
        "teacher": 1527.0,
        "person": 1413.0,
        "sit": 1034.0,
        "perimeter": 1540.0,
    }[role]
    lower = ease((low - y) / 48.0)
    # Keep the high-frequency scars, dead skin and the eye sockets.
    # The correction can never lift a deep crease to the value of
    # the neighbouring lit plane or print a collar across the neck.
    dark = ease((29.0 - level) / 19.0)
    socket = ease((lift - 3.0) / 14.0)
    bleach = ease((level - 80.0) / 28.0) * ease((-lift - 8.0) / 19.0)
    guard = 1.0 - np.maximum(0.79 * dark * socket, 0.64 * bleach)
    cap = (8.7 + np.minimum(15.0, level * 0.19)) / (1.0 + 0.18 * stage)
    if role == "corridor":
        guard *= 1.0 - 0.57 * lower
        guard *= 1.0 - 0.25 * socket
        cap *= 0.63
    else:
        guard *= 1.0 - lower * (0.42 + 0.25 * socket)
    if role == "perimeter":
        guard *= 1.0 - 0.88 * ease((1613.0 - y) / 58.0)
    if role == "person":
        guard *= 1.0 - 0.62 * lower
    if role == "roam":
        neck = ease((1606.0 - y) / 32.0)
        guard *= 1.0 - neck * (0.47 + 0.53 * ease(lift / 1.5))
    cap = cap[:, None]
    limited = guard[:, None] * cap * np.tanh(shift / cap)
    if role == "roam":
        # Muted cast shadow of the wet strands and the helix underneath.
        ear = (
            ease((abs(x) - 58.0) / 19.0)
            * ease((y - 1622.0) / 25.0)
            * ease((1742.0 - y) / 44.0)
        )
        ear *= ease((z + 78.0) / 28.0) * ease((29.0 - z) / 30.0)
        limited -= ear[:, None] * base * (0.33 / (stage + 1.0))
        brow = ease((y - 1610.0) / 64.0) * ease((-z + 14.0) / 62.0)
        limited -= brow[:, None] * base * (0.146 / (stage + 1.0))
    return limited


def schoolmate(standing, standing_source, seated):
    """Use the shared X05 pattern. No furniture enters the seated costume."""
    from io import BytesIO

    from atelier.pigment import encode
    from PIL import Image

    def unpack(blob):
        return np.asarray(Image.open(BytesIO(blob)), dtype=np.float32)

    if (standing.role, standing_source.role, seated.role) != (
        "person",
        "person",
        "sit",
    ):
        raise ValueError("Mismatched X05 views")
    for p, q in zip(standing.parts, seated.parts, strict=True):
        if not np.array_equal(p["TEXCOORD_0"], q["TEXCOORD_0"]):
            raise ValueError("Seated atlas layout changed")
    for i, scale in [(0, 0.65), (2, 0.72), (3, 0.92), (4, 0.53), (6, 0.42), (8, 0.32)]:
        spec = seated.doc["images"][i]
        reference = standing_source.g.image_bytes(i)
        developed = standing.g.image_bytes(i)
        target = seated.g.image_bytes(i)
        # Keep the original shading of flexed joints. Only move the
        # change in albedo between their two corresponding UV charts.
        adjustment = unpack(developed) - unpack(reference)
        original = unpack(target)
        rgb = original + scale * adjustment
        if i == 4:
            from .packing import seated_cloth

            seated.changes[spec["bufferView"]] = seated_cloth(target, rgb)
            continue
        if i == 6:
            rgb *= 0.94
        seated.changes[spec["bufferView"]] = encode(target, rgb)
