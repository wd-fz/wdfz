"""Bake the suit, trousers and footwear into the existing atlases."""

from io import BytesIO

import numpy as np
from boy.raster import zbuffer
from meshutil import vertex_normals
from PIL import Image
from pupils.atlas import encode
from pupils.parts import piece
from pupils.shape import bell, ease
from pupils.tone import mottle
from scipy.ndimage import distance_transform_edt

from .fabric import panel, uniform
from .topology import loops, order


def grain(x, y, z):
    u, v, w = mottle(x, y, z)
    return 1.67 * u + 1.24 * v + 1.37 * w


def shade(lum, tone):
    return lum[:, None] + tone


def pants(q, old):
    x, y, z, nx, ny, nz, ao = q.T
    a = np.abs(x)
    crease = a - 88.2 + 2.7 * np.sin(0.015 * y + 0.05 * z)
    tuck = bell(crease, 0.0, 3.1) * (ease((-nz - 0.55) / 0.34) + ease((nz - 0.55) / 0.34))
    shadow = bell(crease, 4.7, 2.9) * ease((np.abs(nz) - 0.5) / 0.39)
    fold = ease((y - 90.0) / 115.0) * ease((815.0 - y) / 162.0)
    source = np.clip(old, 6.0, 59.0)
    sub = ease((y - 753.0) / 92.0)
    detail = grain(x, y, z)
    rise = (
        4.8
        * np.sin(0.134 * y + 0.029 * x - 0.077 * z + 0.8 * np.sin(z * 0.048))
        * bell(y, 148.0, 71.0)
    )
    edge = bell(y, 92.0 + 10.0 * ease((-z - 39.0) / 44.0), 1.1)
    slant = 3.75 * np.sin(0.041 * x + 0.051 * z + 0.073 * y) * bell(y, 476.0, 55.0)
    value = 23.6 + detail * 0.84 + rise + slant - edge * 2.35
    face = shade(value, [-1.8, -1.0, 2.9])
    amount = 0.43 + 0.51 * np.maximum(sub, ease((170.0 - y) / 58.0))
    amount = np.maximum(amount, ease((np.max(old, axis=1) - 55.0) / 31.0))
    rgb = source + amount[:, None] * (face - source)
    rgb += (fold * (4.4 * tuck - 3.2 * shadow))[:, None]
    center = bell(x, 0.0, 21.0) * ease((-z - 90.0) / 27.0)
    fly = (3.1 * bell(x, 6.0, 2.35) - 6.6 * bell(x, 8.1, 2.36)) * ease((y - 785.0) / 33.0) * center
    rgb += fly[:, None]
    return rgb * (1.0 - 0.53 * ao - 0.13 * bell(y, 852.0, 12.0) - 0.19 * sub)[:, None]


def shoes(q, old):
    x, y, z, nx, ny, nz, ao = q.T
    a = np.abs(x)
    mid = 80.5 - z * 0.103
    span = a - mid
    body = grain(x, y, z)
    upper = ease((y - 15.0) / 10.0)
    toe = ease((-z - 107.0) / 33.0)
    shine = bell(span, -4.2, 23.0) * bell(z, -162.0, 19.0) * ease((ny - 0.04) / 0.74)
    heel = ease((z + 6.0) / 23.0)
    joint = z + 132.0 - 0.0021 * span**2
    stitch = bell(joint, 2.37, 0.56) * (0.27 + 0.73 * ease(np.cos(2.4 * span + 0.34 * y)))
    seam = bell(joint, 0.0, 1.14)
    ripple = np.sin(0.63 * z + 0.027 * span + 0.0049 * span**2)
    tongue = bell(z, -104.0, 17.0) * ease((ny - 0.11) / 0.6)
    apron = bell(z, -74.0, 27.0) * bell(span, 0.0, 22.0)
    port = bell(np.abs(span), 24.0, 2.2) * bell(z, -73.0, 16.0)
    welt = bell(y, 15.7 + 3.3 * heel, 1.5)
    rim = bell(y, 20.6 + 3.3 * heel, 1.6)
    tread = np.cos(0.96 * z + 0.28 * x) * bell(y, 6.6, 4.1)
    sole = 14.0 + body * 0.64 + 3.0 * tread + 10.4 * welt - 8.0 * rim
    base = 26.4 + body * 0.69 + 2.4 * ny + 38.0 * shine + 7.4 * toe
    base += 5.41 * stitch - 10.6 * seam + 4.47 * bell(joint, -1.87, 1.21)
    base += 3.25 * ripple * tongue - 7.4 * apron - 9.6 * port
    leather = shade(sole + (base - sole) * upper, [-1.0, -0.28, 3.13])
    old_weight = 0.26 + 0.32 * upper * (1.0 - toe)
    ink = leather + (np.clip(old, 6.0, 76.0) - leather) * old_weight[:, None]
    return ink * (1.0 - 0.61 * ao)[:, None]


def socks(q, old):
    x, y, z, nx, ny, nz, ao = q.T
    value = 18.0 + 1.7 * np.cos(2.7 * x - 0.44 * y + 0.97 * z) + grain(x, y, z)
    return shade(value * (1.0 - 0.52 * ao), [-0.37, 0.22, 1.36])


def laces(q, old):
    x, y, z, nx, ny, nz, ao = q.T
    rib = 2.83 * np.cos(4.18 * x + 1.63 * z + 0.76 * y)
    value = 28.2 + rib + grain(x, y, z) + 8.0 * ny - 3.1 * nz
    return shade(value * (1.0 - 0.47 * ao), [-1.0, 0.1, 3.7])


def fit(a, d, data, ao):
    p = a.by_name("R06_casualsuit")
    src = a.source(p)
    pixels = np.asarray(Image.open(BytesIO(a.g.image_bytes(src))).convert("RGB")).copy()
    h, w = pixels.shape[:2]
    uv = p["TEXCOORD_0"] * [w, h]
    f, b = zbuffer(uv, np.zeros(len(uv)), p["indices"], (h, w))[1:]
    used = f >= 0
    offset = 0
    active = np.zeros_like(used)
    for name, size, fn in [
        ("coat", 6256, uniform),
        ("pants", 5341, pants),
        ("shoes", 759, shoes),
        ("socks", 144, socks),
        ("laces", 52, laces),
    ]:
        if name in data:
            _, v, t, r, back = data[name]
        else:
            _, v, t, r, back = piece(a, "R06_casualsuit", size)
        v = d.get(name, v)
        occ = ao[offset : offset + len(v)]
        offset += len(v)
        features = np.c_[v, vertex_normals(v, t), occ]
        if name == "coat":
            rings = {len(e): e for e in loops(t)}
            features = np.c_[
                features, order(v, t, rings[40]), order(v, t, np.r_[rings[29], rings[30]])
            ]
            prepare = (v, t, r, back, features)
        attrs = np.zeros((len(r), features.shape[1]))
        attrs[r] = features[back]
        mask = used & r[p["indices"][f, 0]]
        active |= mask
        for y in range(0, h, 128):
            sl = slice(y, y + 128)
            m = mask[sl]
            if not m.any():
                continue
            xyz = np.einsum("ij,ijk->ik", b[sl][m], attrs[p["indices"][f[sl][m]]])
            rgb = fn(xyz, pixels[sl][m].astype(float))
            pixels[sl][m] = np.clip(np.rint(rgb), 1, 255).astype("B")
    distance, nearest = distance_transform_edt(~used, return_indices=True)
    edge = (distance > 0.0) & (distance < 7.5)
    pick = tuple(nearest[:, edge])
    border = pixels[edge]
    extend = active[pick]
    border[extend] = pixels[pick][extend]
    pixels[edge] = border
    # The cropped wool reflects much less than the polished buttons.
    # Keep the imported Godot metadata and glTF extension in agreement.
    mat = a.mats[p["material"]]
    mat["extensions"]["KHR_materials_specular"]["specularFactor"] = 0.125
    mat["extras"]["wdfz_specular_factor"] = 0.125
    pixels = panel(a, p, pixels, *prepare)
    encode(a, src, pixels)
