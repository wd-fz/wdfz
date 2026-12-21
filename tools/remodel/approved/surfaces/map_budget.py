"""Enforce the byte ceiling of every original tier, not just the total."""

from io import BytesIO

import cv2
import numpy as np
from PIL import Image


def smooth(data, sigma):
    # Filter in material space across the repeat, including narrow ridges.
    size = int(np.ceil(3 * sigma))
    wrapped = np.pad(data, ((size, size), (size, size), (0, 0)), mode="wrap")
    filtered = cv2.GaussianBlur(wrapped, (2 * size + 1, 2 * size + 1), sigma)
    return filtered[size:-size, size:-size]


def pack(path, ceiling):
    if path.stat().st_size <= ceiling:
        return 0.0
    with Image.open(path) as im:
        original = np.asarray(im).copy()
    rgb = original[..., :3].astype(np.float32)
    normal = path.stem.endswith("_normal")
    for sigma in (0.0, 0.41, 0.55, 0.72, 0.98, 1.32, 1.85, 2.7):
        result = original.copy()
        if sigma:
            lower = smooth(rgb, sigma)
            if normal:
                axis = lower / 127.5 - 1.0
                axis /= np.maximum(0.01, np.linalg.norm(axis, axis=-1, keepdims=True))
                lower = (axis + 1.0) * 127.5
            result[..., :3] = np.clip(np.rint(lower), 0, 255).astype(np.uint8)
        output = BytesIO()
        Image.fromarray(result).save(output, format="PNG", compress_level=9)
        data = output.getvalue()
        if len(data) <= ceiling:
            path.write_bytes(data)
            return sigma
    raise ValueError(f"Material exceeds the original PNG budget: {path.stem}")


def limits(out, code):
    return {p.name: p.stat().st_size for p in (out / "maps").glob(code + "*.png")}


def apply(out, code, ceiling):
    if limits(out, code).keys() != ceiling.keys():
        raise ValueError(f"Material slots changed for {code}")
    for name, size in sorted(ceiling.items()):
        pack(out / "maps" / name, size)
