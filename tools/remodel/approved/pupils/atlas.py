"""Update only the occupied skin and eye islands before compression."""

from io import BytesIO

import numpy as np
from boy.raster import zbuffer
from PIL import Image
from scipy.ndimage import distance_transform_edt

from .parts import piece
from .tone import cap_shader, cotton, face_shader, sclera


def encode(a, src, pix):
    original = a.g.image_bytes(src)
    img = Image.open(BytesIO(original))
    atlas = Image.fromarray(np.clip(np.rint(pix), 0.0, 255.0).astype(np.uint8))
    atlas.format, atlas.layer, atlas.quantization = img.format, img.layer, img.quantization
    for quality in ["keep", 95, 94, 93, 92, 91, 90, 89, 88, 87, 86, 85]:
        out = BytesIO()
        atlas.save(
            out, "JPEG", quality=quality, optimize=True, progressive=True, subsampling="keep"
        )
        if out.tell() <= len(original):
            a.changes[a.doc["images"][src]["bufferView"]] = out.getvalue()
            return
    raise ValueError("R05 skin atlas size exceeded")


def repaint(a, ao):
    p = a.by_name("Skin")
    src = a.source(p)
    pix = np.asarray(Image.open(BytesIO(a.g.image_bytes(src)))).copy()
    h, w = pix.shape[:2]

    def pixels(p):
        uv = p["TEXCOORD_0"] * [w, h]
        return zbuffer(uv, np.zeros(len(uv)), p["indices"], (h, w))[1:]

    f, b = pixels(p)
    used = f >= 0
    mask = np.zeros((h, w), bool)
    for count, shader in [(6857, face_shader), (3164, cap_shader), (100, cotton)]:
        _, v, _, r, iv = piece(a, "Skin", count)
        at = np.zeros((len(p["POSITION"]), 4))
        at[r] = np.column_stack([v[iv], ao[r]])
        m = (f >= 0) & r[p["indices"][f, 0]]
        for off in range(0, h, 112):
            band = slice(off, off + 112)
            valid = m[band]
            if not valid.any():
                continue
            q = np.einsum("ij,ijk->ik", b[band][valid], at[p["indices"][f[band][valid]]])
            original = pix[band][valid]
            result = np.clip(np.rint(shader(q, original.astype(float))), 0, 255).astype(np.uint8)
            mask[band][valid] = np.any(result != original, axis=1)
            pix[band][valid] = result
    eye = a.by_name("high-poly")
    f, b = pixels(eye)
    m = (f >= 0) & ~used
    q = np.einsum("ij,ijk->ik", b[m], eye["POSITION"][eye["indices"][f[m]]].astype(float) * 1000.0)
    pix[m] = np.rint(sclera(q, [[-28.74, 1583.02, -145.0], [33.08, 1581.50, -143.6]])).astype(
        np.uint8
    )
    mask |= m
    dist, near = distance_transform_edt(~(used | m), return_indices=True)
    clear = (dist > 0) & (dist < 6)
    rr = tuple(near[:, clear])
    outside = pix[clear]
    allowed = mask[rr]
    outside[allowed] = pix[rr][allowed]
    pix[clear] = outside
    encode(a, src, pix)
