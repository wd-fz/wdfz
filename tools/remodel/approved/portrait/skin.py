"""Bake a continuous temple, hairline and pinna material in physical units."""

from io import BytesIO

import numpy as np
from boy.raster import zbuffer
from finish_mesh import bell, ease
from PIL import Image
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import distance_transform_edt

LINE = [
    (-132, 1641),
    (-101, 1627),
    (-88, 1616),
    (-77, 1609),
    (-69, 1597),
    (-61, 1581),
    (-56, 1582),
    (-48, 1590),
    (-38, 1592),
    (-29, 1585),
    (-19, 1581),
    (-10, 1574),
    (-3, 1564),
    (6, 1543),
    (12, 1533),
    (37, 1524),
    (67, 1532),
    (100, 1545),
]


def shader(P, src):
    x, y, z, ear, ao, shirt, f, b = P.T
    a = np.abs(x + 1.8)
    side = np.sign(x)
    mask = (
        ease((a - 23.0) / 24)
        * ease((z + 120) / 25)
        * ease((y - 1446) / 64)
        * ease((1662 - y) / 43)
        * ease((54 - z) / 32)
    )
    mask *= 1.0 - ease((-z - 80) / 24) * ease((y - 1588) / 26)
    mask *= 1.0 - 0.63 * ease((y - 1609.0) / 24.0)
    # Ordered long bundles with fine secondary wisps. Phase follows gravity
    # below each temple, bends forward near the top and varies on both sides.
    q = (
        z
        + 0.028 * (y - 1570)
        + 0.0019 * (y - 1580) ** 2
        + 0.37 * side
        + 0.06 * x
        + 2.25 * np.sin(z * 0.086 + y * 0.04 + side * 2.0)
        + 0.54 * np.sin(y * 0.113 - 0.35 * side + 0.167 * z)
    )
    q += 0.043 * (y - 1585.0) * np.sin(0.127 * z + side * 0.38 + y * 0.049)
    bundles = (
        np.sin(q * 1.36) + 0.50 * np.sin(q * 2.13 + 0.013 * y) + 0.40 * np.cos(q * 4.64 - x * 0.17)
    )
    fine = np.sin(6.93 * q + 0.02 * y) + 0.76 * np.sin(3.78 * q + 0.1 * x) + 0.42 * np.sin(q * 9.7)
    line = PchipInterpolator(*np.asarray(LINE).T)(z)
    d = y - line - side * 1.5 - 3.1 * bundles - 2.35 * fine
    tip = ease((d + 12.0) / 24.0)
    # Unify the neck, cheek and ear base, keeping fine pores and soft warmth.
    phase = np.sin(1.56 * x + 2.94 * z + 1.41 * y) * 23.6 + np.cos(y * 3.9 + z * 0.83)
    grain = (
        0.77 * np.sin(phase)
        + 0.46 * np.cos(phase * 1.956)
        + 0.61 * np.cos(1.1 * x - 1.71 * y + np.cos(z) * 3.1)
    )
    tissue = np.tile([166.0, 136.0, 124.0], (len(x), 1))
    tissue[:, 0] += 4.0 * bell(y, 1568.0, 24.0) + 2.0 * bell(z, -67.0, 22.0)
    tissue[:, 2] += 3.3 * bell(y, 1573.0, 28.0)
    value = (
        1.0
        - 0.15 * ease((z + 103) / 76)
        - 0.155 * ease((1550 - y) / 35)
        - 0.044 * bell(y, 1592, 20)
    )
    value -= 0.086 * bell(d, -5, 11) + 0.063 * bell(z, -80, 17) * bell(y, 1600, 20)
    tissue = tissue * value[:, None] + grain[:, None] * 1.20
    hair = np.tile([24.0, 23.0, 28.0], (len(x), 1))
    hair += (
        2.1 * bundles
        + 0.98 * fine
        + 4.3 * bell(y, 1627, 29)
        - 2.8 * bell(y, 1540, 32)
        + 1.33 * grain
        + 2.7 * np.sin(q * 0.37 + 0.1 * x + 0.05 * y)
    )[:, None]
    # The rim and the tragus are skin, including the edge in front of hair.
    wax = np.tile([159.0, 119.0, 102.0], (len(x), 1))
    wax += np.c_[4 * bell(y, 1560.0, 8.0), 3 * bell(y, 1583.0, 9.0), 5 * bell(y, 1597.0, 12.0)]
    wax += (grain * 0.9)[:, None]
    top = 1606.6 - 0.039 * (z + 23.0 - side * 0.65) ** 2
    arch = ease((top - y + 3.4 + 1.1 * bundles) / 8.4)
    arch = np.maximum(arch, ease((1582.0 - y) / 16.0))
    pin = ear * arch * ease((-z - 4.0) / 10.0)
    pin = np.maximum(pin, ear * ease((a - 72.0) / 5.0) * ease((1607.0 - y) / 4.0))

    base = tissue + (hair - tissue) * tip[:, None]
    base += (wax - base) * pin[:, None]
    base *= (1.0 - np.minimum(0.52, ao * 1.0))[:, None]
    rim = ease((a - 70.0) / 9.0) * pin
    base -= rim[:, None] * np.array([4.0, 2.0, 0.0])
    # Soft tissue warmth, light falloff below the mandible, and the hair roots.
    sideburn = ease((y - 1570.0) / 40.0)
    base *= (
        1.0
        - 0.104 * pin[:, None]
        - 0.028 * tip[:, None]
        - 0.042 * (ease((x - 32.0) / 23.0) * (1.0 - sideburn) * bell(y, 1565, 38))[:, None]
    )
    w = ease((y - 1390.0) / 20.0) * ease((1524.0 - y) / 29.0) * ease((-z + 23.0) / 38.0)
    neck = (
        np.array([143.0, 115.0, 98.0])
        * (
            1.0
            - 0.095 * ease((z + 75.0) / 54.0)
            - 0.084 * bell(y, 1490.0, 19.0)
            + 0.036 * bell(a, 23.0, 10.0)
        )[:, None]
        + grain[:, None]
    )
    target = src + (base - src) * mask[:, None]
    target += 0.996 * w[:, None] * (neck - target)
    from .collar import cotton

    on = shirt > 0.9
    target[on] = cotton(P[on, -2:])
    return np.clip(np.rint(target), 0, 255).astype("uint8")


def material(actor, b, ear, res):
    from .collar import shape_polo

    if actor.role == "xu":
        from . import xu

        tags = xu.tags(actor)
        bake = xu.complexion
    if actor.role == "lin":
        tags = shape_polo(actor)
        bake = shader
    if actor.role == "qiao":
        from . import qiao

        tags = qiao.tags(actor)
        bake = qiao.complexion
    if actor.role == "shen":
        from . import shen

        tags = shen.tags(actor)
        bake = shen.complexion
    part = actor.by_name("Skin")
    index = actor.source(part)
    original = actor.g.image_bytes(index)
    img = Image.open(BytesIO(original))
    w, h = img.size
    if actor.role == "shen":
        from . import bridge

        under = bridge.surface(actor, np.asarray(img))
    f = part["indices"]
    top = part["POSITION"][:, 1] > 1.37
    if actor.role != "lin":
        top &= (b >= 0) | (tags[:, 0] > 0.5)
    f = f[np.all(top[f], axis=1)]
    attrib = np.column_stack(
        [
            part["POSITION"] * 1000.0,
            np.where(b < 0, 0.0, ear[b]),
            np.where(b < 0, 0.0, res["occlusion"][b]),
            tags,
        ]
    )
    uv = part["TEXCOORD_0"] * [w, h]
    _, ids, bary = zbuffer(uv, np.zeros(len(attrib)), f, (h, w))
    surface = np.asarray(img).copy()
    for off in range(0, h, 192):
        band = slice(off, off + 192)
        valid = ids[band] >= 0
        if not valid.any():
            continue
        xyz = np.einsum("ij,ijk->ik", bary[band][valid], attrib[f[ids[band][valid]]])
        src = surface[band][valid].astype(float)
        if actor.role == "shen":
            under(xyz, src)
        surface[band][valid] = bake(xyz, src)
    # Avoid touching neighbouring eyes and hands on the shared atlas.
    protect = []
    for surf in actor.parts:
        if actor.source(surf) != index:
            continue
        t = surf["indices"]
        if surf is part:
            t = t[~np.all(top[t], axis=1)]
        if not len(t):
            continue
        from boy.raster import silhouette

        protect.append(silhouette(surf["TEXCOORD_0"] * [w, h], t, (h, w), sub=1) > 0)
    clear = (ids < 0) & ~np.logical_or.reduce(protect)
    dist, ref = distance_transform_edt(clear, return_indices=True)
    outside = (dist < 8.0) & clear
    row, col = ref[:, outside]
    use = np.any(surface[row, col] != np.asarray(img)[row, col], axis=1)
    yy, xx = np.where(outside)
    surface[yy[use], xx[use]] = surface[row[use], col[use]]
    if actor.role == "xu":
        from . import xu_gloss as xcomb

        xu.irides(actor, surface)
        xcomb.apply(actor, surface, "rgb")
        xcomb.encode(actor, 5, "normal")
    else:
        from . import handtone

        portrait, protected = handtone.shade(actor, surface)
    # Keep this pass within the first portrait bake as well as the source GLB.
    ceiling = {"lin": 435750, "shen": 413272, "qiao": 454387}.get(actor.role, len(original))
    output = Image.fromarray(surface)
    output.format, output.layer, output.quantization = img.format, img.layer, img.quantization
    # Preserve the exact DCT tables of the portrait pass when rebaking hands.
    quality = {"lin": [89], "shen": [88], "qiao": [89]}
    for q in quality.get(actor.role, ["keep", 89, 88, 87, 86, 84, 82, 80]):
        bio = BytesIO()
        output.save(bio, "JPEG", quality=q, optimize=True, progressive=True, subsampling="keep")
        if bio.tell() <= min(len(original) - 33, ceiling):
            if actor.role in quality:
                check = Image.fromarray(portrait)
                check.format, check.layer = img.format, img.layer
                first = BytesIO()
                check.save(
                    first, "JPEG", quality=q, optimize=True, progressive=True, subsampling="keep"
                )
                if not np.array_equal(
                    np.asarray(Image.open(first))[protected],
                    np.asarray(Image.open(bio))[protected],
                ):
                    raise ValueError("hand bake changed the portrait or another chart")
            print("baked", index, q, len(bio.getbuffer()), len(original))
            actor.changes[actor.doc["images"][index]["bufferView"]] = bio.getvalue()
            break
    else:
        raise ValueError("UV size")
    slot = actor.mats["Skin"]["pbrMetallicRoughness"]["metallicRoughnessTexture"]["index"]
    idx = actor.doc["textures"][slot]["source"]
    original = actor.g.image_bytes(idx)
    tex = Image.open(BytesIO(original))
    data = np.asarray(tex).copy()
    _, hit, bar = zbuffer(
        part["TEXCOORD_0"] * tex.size, np.zeros(len(attrib)), f, (tex.height, tex.width)
    )
    take = hit >= 0
    coord = np.einsum("ij,ijk->ik", bar[take], attrib[f[hit[take]]])
    x, y, z, pin, _ = coord[:, :5].T
    strength = (
        ease((abs(x) - 41.0) / 14.0)
        * ease((z + 66.0) / 18.0)
        * ease((y - 1523.0) / 27.0)
        * ease((1635.0 - y) / 23.0)
        * ease((26.0 - z) / 20.0)
    )
    line = data[:, :, 1][take].astype(float)
    data[:, :, 1][take] = np.where(strength > 0.2, 225.0, line).astype(np.uint8)
    if actor.role == "shen":
        seam = bell(y, 1533.0, 4.8) * ease((-z - 104.0) / 10.0) * ease((30.0 - abs(x + 5.5)) / 10.0)
        line = data[:, :, 1][take].astype(float)
        data[:, :, 1][take] = np.maximum(line, np.where(seam > 0.11, 243.0, 0.0)).astype(np.uint8)
    if actor.role == "qiao":
        # Prevent hot highlights inside the occluded seam.
        seam = (
            ease((11.0 - abs(y - 1527.4)) / 7.0)
            * ease((-z - 74.0) / 14.0)
            * ease((29.0 - abs(x + 0.8)) / 7.0)
        )
        line = data[:, :, 1][take]
        # Replace the old painted mouth highlights including the dark back
        # of the oral cavity. Quantise roughness only on this head by <=1.
        fixed = 3 * np.rint(line.astype(float) / 3.0)
        fixed = np.where(seam > 0.27, 246, fixed)
        lip = bell(y, 1525.0, 2.46) * bell(x, 0.0, 12.0) * ease((-z - 98.0) / 8.0)
        fixed -= np.round(49.0 * lip)
        lid = (
            ease((46.0 - abs(x)) / 6.0)
            * ease((abs(x) - 11.0) / 5.0)
            * ease((-z - 65.0) / 9.0)
            * ease((12.0 - abs(y - 1593.0)) / 6.0)
        )
        fixed = np.maximum(fixed, 237.0 * lid)
        matte = (
            ease((18.0 - abs(y - 1544.0)) / 7.0)
            * ease((-z - 81.0) / 16.0)
            * ease((28.0 - abs(x)) / 10.0)
        )
        fixed = np.maximum(fixed, np.where(matte > 0.36, 213.0, 0.0))
        albedo = surface[1::2, 1::2, 0][take].astype(float)
        fixed = qiao.matte(x, y, z, fixed, albedo)
        fixed = np.where(coord[:, 5] > 0.5, 235, fixed)
        data[:, :, 1][take] = fixed.astype(np.uint8)
    if actor.role == "xu":
        data[:, :, 1][take] = xu.roughness(coord, data[:, :, 1][take])
        xcomb.apply(actor, data, "rough")
        g = data[:, :, 1]
        g[:] = np.where((g == 180) | (g == 182), 181, np.where((g == 220) | (g == 222), 221, g))
    output = BytesIO()
    Image.fromarray(data).save(output, "PNG", optimize=True)
    print("roughness", len(original), output.tell())
    if output.tell() <= len(original):
        actor.changes[actor.doc["images"][idx]["bufferView"]] = output.getvalue()
    elif actor.role in ("shen", "qiao", "xu"):
        raise ValueError(actor.role + " roughness budget")
