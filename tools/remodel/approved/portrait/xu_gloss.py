"""Recover the collapsed crown UVs and bake fibre-direction colour, roughness and normals."""

import numpy as np
from boy.raster import zbuffer
from finish_mesh import bell, ease, unit


def root_uv(p, raw, t):
    mask = (p["TEXCOORD_0"][raw] == [0.0, 1.0]).all(-1)
    if mask.all(-1).sum() != 348 or np.any(mask.any(1) & ~mask.all(1)):
        raise ValueError("R04 root UVs")
    raw = raw[mask]
    j = t[mask]
    r, c = j // 109, j % 109
    k = np.where(c > 54, c - 108, c)
    theta = np.interp(k, [-54, -4, 0, 4, 54], [-np.pi, -0.7, 0, 0.7, np.pi])
    radius = 0.98 + 5.3 * r
    u = np.where(
        r <= 1, 1664.0 + radius * np.cos(theta), 1664.0 + 5.2 + 3.97 * (r - 1) - 0.054 * k * k
    )
    v = 1955.0 + np.where(r <= 1, radius * np.sin(theta), k * (1.07 + 1.39 * ease((r - 1.0) / 9.0)))
    coords = np.c_[u, v]
    p["TEXCOORD_0"][raw] = coords / 2048.0


def dye(surface, kind):
    # The previous texture collapsed the entire hairline onto (0, 1).
    # Use the empty strip between the back of the head and the other UV islands.
    scale = len(surface) // 1024
    y, x = np.mgrid[967 * scale : 989 * scale, 823 * scale : 872 * scale]
    x = (x + 0.5) * (2.0 / scale)
    y = (y + 0.5) * (2.0 / scale)
    target = surface[967 * scale : 989 * scale, 823 * scale : 872 * scale]
    ry = y - 1955.0 - 0.37 * np.sin(0.49 * x)
    rx = x - 1664.0
    if kind == "rgb":
        root = 32.1 + bell(ry, 0.0, 0.789) * 36.0 + bell(ry, 0.0, 2.15) * 10.1
        root += bell(np.abs(ry), 6.0, 3.0) * (4.0 + 8.0 * bell(x, 1693.0, 11.0))
        root += 6.15 * np.sin(2.47 * ry + 0.71 * np.cos(0.35 * x) + 0.31 * x) + 1.65 * np.sin(
            5.1 * ry + x * 0.38
        )
        root += 2.43 * np.sin(0.81 * y + rx * 0.177)
        target[:] = (
            np.stack([root * 1.2 + 3.0, root + 2.0, root + 1.0], axis=-1).clip(0, 255).astype(np.uint8)
        )
    elif kind == "normal":
        target[:] = [128, 128, 255]
    elif kind == "rough":
        target[:] = [0, 185, 0]


def apply(a, surf, kind):
    if kind in ("normal", "rgb", "rough"):
        take, free, coord = samples(a, a.hair_panels, surf)
        if kind == "rgb":
            surf[take] = hair_rgb(coord, surf[take])
        elif kind == "rough":
            shine = details(coord)[1]
            from scipy.ndimage import gaussian_filter

            field = np.zeros(take.shape)
            field[take] = shine
            softness = gaussian_filter(field, 1.94)[take]
            packed = np.where(softness > 0.36, 154, np.where(softness < -0.26, 208, 181))
            surf[:, :, 1][take] = packed
        else:
            h = surf[take].astype(float)
            # Recover the in-plane slope of the separated fibre groups.
            # Gradient in existing atlas coordinates is tangent-aligned.
            from scipy.ndimage import gaussian_filter

            m = np.zeros(surf.shape[:2])
            m[take] = details(coord)[0]
            m = gaussian_filter(m, 0.435)
            dy, dx = np.gradient(m)
            n = unit(np.column_stack((-dx[take] * 0.032, dy[take] * 0.032, np.ones(take.sum()))))
            h = (h - [128.0, 128.0, 128.0]) * 0.56 + n * 77.0
            surf[take] = (128.0 + 127.0 * unit(h)).clip(0, 255).astype(np.uint8)
        fill(surf, take, free)
    dye(surf, kind)


def encode(a, idx, kind):
    from io import BytesIO

    from PIL import Image

    b = a.g.image_bytes(idx)
    im = Image.open(BytesIO(b))
    surf = np.asarray(im).copy()
    apply(a, surf, kind)
    c = BytesIO()
    new = Image.fromarray(surf)
    if im.format == "JPEG":
        new.format, new.layer, new.quantization = im.format, im.layer, im.quantization
        new.save(
            c,
            "JPEG",
            quality=89 if idx == 0 else 95,
            subsampling="keep",
            progressive=True,
            optimize=True,
        )
    else:
        new.save(c, "PNG", optimize=True)
    print("extra", idx, len(b), c.tell())
    a.changes[a.doc["images"][idx]["bufferView"]] = c.getvalue()


def samples(actor, panels, surface):
    p = actor.by_name("Skin")
    uv = p["TEXCOORD_0"]
    full = np.zeros((len(uv), 3), np.float32)
    for name, _, r, t, idx, P in panels:
        ncol = P.shape[1]
        full[r] = np.stack((t // ncol, t % ncol, np.full_like(t, 0 if name == "bob" else 1)), -1)
    # Include the entire atlas when computing gutters.
    h, w = surface.shape[:2]
    faces = p["indices"]
    hair = np.zeros(len(uv), bool)
    for name, _, r, *_ in panels:
        hair[r] = 1
    f = np.vstack((faces, actor.by_name("high-poly")["indices"] + len(uv)))
    tex = np.vstack((uv, actor.by_name("high-poly")["TEXCOORD_0"]))
    _, hit, bary = zbuffer(tex * [w, h], np.zeros(len(tex)), f, (h, w))
    face = np.r_[hair[faces].all(1), np.zeros(len(f) - len(faces), bool)]
    take = (hit >= 0) & face[hit]
    data = np.column_stack((p["POSITION"] * 1000.0, full)).astype(float)
    return take, hit < 0, np.einsum("ij,ijk->ik", bary[take], data[f[hit[take]]])


def fill(surface, take, free):
    from scipy.ndimage import distance_transform_edt

    d, u = distance_transform_edt(~take, return_indices=True)
    missing = free & (d < 0.0035 * len(surface))
    surface[missing] = surface[tuple(u[:, missing])]


def streak(u, v):
    # Narrow highlights following a larger strand.
    a = u + 0.62 * np.sin(0.083 * u + 0.062 * v) + 0.37 * np.sin(0.13 * u - 0.087 * v)
    broad = (
        3.61 * np.sin(0.28 * a + 0.33 * np.cos(0.112 * u))
        + 2.36 * np.sin(0.72 * a - 0.004 * v)
        + 1.06 * np.cos(1.115 * a)
    )
    mid = 2.39 * np.sin(1.82 * a + np.sin(0.36 * u)) + 1.96 * np.cos(3.14 * a + 0.018 * v)
    fine = 4.0 * np.maximum(0.0, np.cos(4.37 * a + 0.052 * v)) ** 6 + 1.94 * np.sin(
        5.79 * a - 0.036 * v
    )
    return broad + mid + fine - 1.0


def details(info):
    x, y, z, r, c, lock = info.T
    right = x + 8.0
    dist = np.abs(right)
    54.0 - np.abs(c - 54.0)
    # The fringe fans out of the crown. Above the brows its strands follow
    # the curvature of the forehead, then turn back to meet the earlobe.
    h = np.logaddexp(0.0, (y - 1580.0) / 15.0) * 15.0
    axis = dist * 0.98 + 0.116 * z + 0.054 * (y - 1580.0)
    fore = np.hypot(axis, 0.96 * h) + 2.3 * np.tanh((y - 1550.0) / 24.0) + 1.86 * np.tanh(right / 17.0)
    back = (c - 54.0) * 4.27 + 0.054 * (y - 1525.0) + 3.2 * np.sin(0.09 * r + 0.089 * c)
    w = ease((-z + 46.0) / 75.0) * ease((y - 1518.0) / 64.0)
    # Introduce a soft change of direction in the plane of the winding.
    side = np.arctan2(x + 3.0, z + 6.0) * 85.0 + 0.068 * (y - 1540.0)
    wside = ease((np.abs(x) - 68.0) / 29.0) * ease((1681.0 - y) / 50.0)
    curtain = (1.0 - wside) * streak(back, y) + wside * streak(side, y + z * 0.26)
    pattern = (1.0 - w) * curtain + w * streak(fore, y + 0.39 * x + 0.21 * z)
    # Fade into the two swept locks at the root.
    b = ease((r - 5.0) / 12.0) * lock
    pattern += b * (streak(c * 1.72 + r * 0.091, y) - pattern)
    height = np.logaddexp(0.0, (y - 1583.0) / 11.0) * 11.0
    lateral = x + 9.8 + 1.95 * np.sin(0.089 * z)
    phi = np.hypot(lateral * 0.97, height)
    warp = 0.33 * np.sin(0.18 * lateral) + 0.59 * np.sin(0.042 * z) + 0.68 * np.sin(0.094 * phi)
    flow = phi + 0.029 * lateral + 1.5 * warp
    gleam = (
        0.52 * np.cos(0.32 * flow - 0.52)
        + 0.28 * np.sin(0.56 * flow + 1.9)
        + 0.36 * np.sin(0.161 * flow - 0.37)
    )
    roots = ease((y - 1592.0) / 32.0) * ease((-z + 23.0) / 68.0)
    common = streak(1.2 * flow + 0.58 * warp, y - 0.17 * z)
    curtain = streak(side + 0.37 * np.sin(0.18 * z), y)
    crown = roots * bell(y, 1662.0, 42.0)
    wave = (np.sin(0.42 * y + 0.067 * x + 0.144 * z) + np.sin(0.15 * x + 0.3 * z - 0.21 * y)) * 1.16
    grain = 1.44 * np.sin(4.33 * x + 0.72 * z + 1.72 * np.sin(2.14 * y)) + 1.74 * np.cos(
        2.85 * z - 0.81 * x + 1.41 * np.cos(3.1 * y)
    )
    tone = (
        0.63 * pattern
        + 0.45 * roots * common
        + 0.26 * (1.0 - roots) * curtain
        + 0.38 * wave
        + 1.10 * grain
    )
    shine = crown * (0.21 + gleam) + 0.054 * tone + 0.17 * np.cos(0.14 * side - 0.055 * y)
    return tone, shine, crown


def hair_rgb(info, orig):
    x, y, z, r, c, lock = info.T
    a = 54.0 - np.abs(c - 54.0)
    dist = abs(x + 8.0)
    pattern, shine, crown = details(info)
    fore = z * 0.63 + 0.92 * x
    luma = orig.astype(float) @ np.array([0.34, 0.48, 0.18])
    common = 23.8 + 0.528 * np.clip(luma - 25.0, -15.0, 32.0) + 1.42 * pattern
    common += shine * 5.6 + 3.55 * crown
    common += 3.0 * bell(z, -41.0, 40.0) * bell(y, 1570.0, 59.0)
    common += 3.4 * bell(a, 5.0, 4.0) * bell(y, 1533.0, 61.0)
    common -= 0.3 * lock * ease((r - 24.0) / 8.0)
    common += bell(y, 1670.0, 17.0) * (4.7 + 1.43 * np.sin(z * 0.13))
    common += bell(dist, 25.0, 26.0) * bell(y, 1650.0, 15.0) * (3.0 + 0.26 * pattern)
    common -= ease((3.0 - a) / 3.0) * ease((r - 19.0) / 6.0) * 6.0
    tint = 1.75 + 0.85 * np.cos(fore * 0.09) + 1.5 * bell(x, 65.0, 50.0) * bell(y, 1610.0, 50.0)
    color = np.stack((common * 1.107 + tint, common, common * 1.02 - 0.32 * tint), axis=1)
    color *= 1.0 - 0.26 * ease((r - 66.0) / 3.0)[:, None]
    return np.uint8(np.clip(np.rint(color), 6.0, 108.0))
