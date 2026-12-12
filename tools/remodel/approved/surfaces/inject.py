"""Mix a photographed microrelief into a normal atlas before packaging it."""
from pathlib import Path
import os

import numpy as np
from PIL import Image

MAPS = Path(__file__).resolve().parents[4] / 'assets/campus/finishes/maps'


def inject(path, mask, id, strength=.25, repeat=6):
    """Apply to one region of a tangent-space PNG. The mask is boolean or 0..1."""
    path = Path(path)
    with Image.open(path) as im:
        normal = np.asarray(im.convert('RGB'), np.float32) / 127.5 - 1
    h, w = normal.shape[:2]
    with Image.open(MAPS / (id + '_normal.png')) as im:
        cell = im.resize((max(2, w // repeat), max(2, h // repeat)), Image.Resampling.LANCZOS)
        relief = np.asarray(cell.convert('RGB'), np.float32) / 127.5 - 1
    if mask is None:
        mask = np.ones((h, w), np.float32)
    else:
        mask = np.asarray(mask, np.float32)
        if mask.shape != (h, w):
            mask = np.asarray(Image.fromarray(mask).resize((w, h), Image.Resampling.BILINEAR))
    row, col = np.where(mask > 0)
    base = normal[row, col]
    layer = relief[row % relief.shape[0], col % relief.shape[1]]
    # Add slopes, preserve the base orientation for a neutral detail texture.
    base[:, :2] += (strength * mask[row, col] * base[:, 2] / layer[:, 2].clip(.1))[:, None] * layer[:, :2]
    normal[row, col] = base / np.linalg.norm(base, axis=1, keepdims=True).clip(1e-5)
    tmp = path.with_suffix('.building')
    Image.fromarray(np.rint((normal + 1) * 127.5).clip(0, 255).astype('uint8')).save(tmp, format='PNG')
    os.replace(tmp, path)
