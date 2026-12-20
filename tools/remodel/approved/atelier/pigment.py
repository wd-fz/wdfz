"""Use fitted, view-independent RGB offsets on the existing mesh and UV layout."""

from io import BytesIO
from pathlib import Path

import numpy as np
from finish_mesh import Finish
from PIL import Image
from relief import pack
from scipy.ndimage import distance_transform_edt

FIELDS = Path(__file__).with_name("fields")


def encode(source, pixels):
    """Keep the atlas dimensions, channels and byte ceiling for this image."""
    result = Image.fromarray(np.clip(np.rint(pixels), 0, 255).astype(np.uint8))
    old = Image.open(BytesIO(source))
    if old.size != result.size or old.mode != result.mode or old.format != "JPEG":
        raise ValueError("Expected an existing opaque albedo atlas")
    result.format, result.layer, result.quantization = old.format, old.layer, old.quantization
    for quality in ("keep", *range(94, 59, -1)):
        io = BytesIO()
        result.save(
            io, "JPEG", quality=quality, subsampling="keep", optimize=True, progressive=True
        )
        if io.tell() <= len(source):
            return io.getvalue()
    raise ValueError(f"Atlas {old.size} needs {io.tell()} bytes vs {len(source)}")


def apply(path, family, fields=FIELDS):
    actor = Finish(path)
    spec = fields / (family + "_" + actor.role + ".npz")
    with np.load(spec, allow_pickle=False) as coefficients:
        for key in coefficients.files:
            index = int(key)
            p = actor.parts[index]
            offset = coefficients[key].astype(np.float32)
            paint(actor, p, offset)
    pack(actor.g, path, actor.changes)


def paint(actor, p, offset):
    from boy.raster import zbuffer

    if offset.shape != p["POSITION"].shape:
        raise ValueError(f"Unexpected topology for {actor.role}")
    slot = actor.source(p)
    view = actor.doc["images"][slot]["bufferView"]
    if view in actor.changes:
        raise ValueError("Atlas referenced by two independently fitted surfaces")
    old = actor.g.image_bytes(slot)
    image = Image.open(BytesIO(old))
    w, h = image.size
    faces = p["indices"]
    _, lookup, bary = zbuffer(p["TEXCOORD_0"] * [w, h], np.zeros(len(offset)), faces, (h, w))
    rgb = np.asarray(image).astype(np.float32)
    # Interpolate over the actual UV triangles. Extend the adjustment
    # across the padding only, to avoid colour seams under mipmapping.
    valid = lookup >= 0
    adjustment = np.zeros_like(rgb)
    for j in range(0, h, 128):
        rows = slice(j, j + 128)
        mask = valid[rows]
        values = offset[faces[lookup[rows][mask]]]
        adjustment[rows][mask] = np.einsum("ij,ijk->ik", bary[rows][mask], values)
    del lookup, bary
    distance, closest = distance_transform_edt(~valid, return_indices=True)
    edges = np.where((distance > 0) & (distance < 7))
    adjustment[edges] = adjustment[tuple(q[edges] for q in closest)]
    del distance, closest
    actor.changes[view] = encode(old, rgb + adjustment)
