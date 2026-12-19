"""Bake a function of 3-D garment coordinates on the existing model atlas."""

from io import BytesIO

import numpy as np
from PIL import Image
from scipy import ndimage as ndi


def bake(actor, p, fields, paint, normal=False, base=None):
    from boy.raster import zbuffer

    if normal:
        tex_id = actor.mats[p["material"]]["normalTexture"]["index"]
        slot = actor.doc["textures"][tex_id]["source"]
    else:
        slot = actor.source(p)
    index = actor.doc["images"][slot]["bufferView"]
    original = actor.g.image_bytes(slot)
    img = Image.open(BytesIO(original))
    v = np.column_stack([p["POSITION"].astype(float) * 1000, fields])
    t = p["indices"]
    data = np.asarray(img).copy()
    if base is not None:
        data[:] = base
    _, lookup, weight = zbuffer(p["TEXCOORD_0"] * img.size, np.zeros(len(v)), t, img.size[::-1])
    for i in range(0, img.height, 192):
        section = slice(i, i + 192)
        mask = lookup[section] >= 0
        if not mask.any():
            continue
        P = np.einsum("ij,ijk->ik", weight[section][mask], v[t[lookup[section][mask]]])
        source = data[section][mask].astype(float)
        out = paint(P, source, normal)
        data[section][mask] = np.clip(np.rint(out), 0, 255).astype("uint8")
    dist, ref = ndi.distance_transform_edt(lookup < 0, return_indices=True)
    y, x = np.where((dist > 0) & (dist < 8))
    r, c = ref[:, y, x]
    different = np.any(data[r, c] != np.asarray(img)[r, c], axis=1)
    data[y[different], x[different]] = data[r[different], c[different]]
    texture = Image.fromarray(data)
    texture.format, texture.layer, texture.quantization = img.format, img.layer, img.quantization
    for quality in ["keep", 89, 88, 87, 86, 85, 84, 83, 82, 81, 80]:
        stream = BytesIO()
        texture.save(stream, "JPEG", quality=quality, optimize=True, subsampling="keep", progressive=True)
        if stream.tell() <= len(original):
            print("weave", slot, quality, stream.tell(), len(original))
            actor.changes[index] = stream.getvalue()
            return
    raise ValueError("Garment image budget")
