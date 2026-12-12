"""R06 final contour pass in rig space and corresponding high-resolution UV transfers."""

import numpy as np
from scipy import ndimage
from meshutil import laplacian, vertex_normals
from refine import ease


def falloff(x, y, cx, cy, dx, dy):
    return np.exp(-(((x - cx) / dx) ** 2) - ((y - cy) / dy) ** 2)


def reshape(parts):
    """Move only the head and its hair. Both share the revised occipital profile."""
    head, hair = parts["head"], parts["hair"]
    v = head["V"]
    x, y, z = v.copy().T
    # Bring the helix below the temples of the glasses. Round the lobes
    # without moving the jaw directly beneath them.
    ear = ease((abs(x) - 0.061) / 0.013) * ease((z + 0.052) / 0.022) * ease((0.020 - z) / 0.016)
    ear *= ease((1.637 - y) / 0.016) * ease((y - 1.540) / 0.016)
    v[:, 0] += ear * np.where(x < 0, 0.0065, -0.0002) * ease((abs(x) - 0.066) / 0.023)
    v[:, 1] -= ear * (0.008 * ease((y - 1.562) / 0.046) - 0.001)
    v[:, 2] += ear * 0.0015
    v[:, 0] += np.sign(x) * 0.0028 * ear * np.exp(-(((y - 1.562) / 0.012) ** 2))
    # The chin projects too far forward below the mouth in profile.
    v[:, 2] += 0.0038 * ease((1.564 - y) / 0.032) * ease((y - 1.478) / 0.024) * ease((-0.072 - z) / 0.040)
    L = laplacian(head["T"], len(v))
    for _ in range(7):
        v -= (0.34 * ear[:, None]) * (L @ v)

    for mesh in [hair, head]:
        q = mesh["V"]
        x, y, z = q.copy().T
        nape = ease((z - 0.020) / 0.058) * ease((y - 1.515) / 0.045)
        q[:, 2] -= nape * (0.005 * np.exp(-(((y - 1.574) / 0.037) ** 2)) + 0.0011)
        q[:, 0] *= 1 - 0.024 * nape * ease((1.652 - y) / 0.064)

    h = hair["V"]
    x, y, z = h.copy().T
    # Sweep the parting over the left brow. The central fringe needs to
    # taper back to the forehead, while the lock over the temple hangs lower.
    front = ease((-0.036 - z) / 0.043)
    edge = ease((1.701 - y) / 0.026)
    lift = falloff(x, y, 0.014, 1.674, 0.017, 0.027)
    h[:, 1] += front * (
        0.013 * lift
        - 0.016 * falloff(x, y, 0.052, 1.688, 0.023, 0.019)
        - 0.011 * falloff(x, y, 0.063, 1.684, 0.015, 0.022)
    )
    h[:, 2] += 0.0085 * lift * front
    h[:, 2] -= 0.0080 * front * falloff(x, y, 0.049, 1.690, 0.017, 0.021)
    # A shallower saddle at the parting and a less uniform outer rim.
    h[:, 1] -= 0.0055 * falloff(x, y, -0.038, 1.718, 0.008, 0.020) * ease((0.037 - z) / 0.083)
    h[:, 0] += 0.0041 * falloff(x, y, 0.081, 1.65, 0.03, 0.062)
    h[:, 0] += 0.0024 * falloff(x, y, -0.084, 1.639, 0.03, 0.059)
    h[:, 2] -= 0.006 * edge * ease((abs(x) - 0.056) / 0.019) * ease((-0.012 - z) / 0.035)
    L = laplacian(hair["T"], len(h))
    for _ in range(4):
        h -= (0.26 + 0.28 * edge * front)[:, None] * (L @ h)
    # Sink the lower edge into the measured forehead instead of leaving
    # a flat skirt visible in front of the brow. Depth is sampled from the
    # fitted scalp, so this remains a solid three-dimensional volume.
    from raster import zbuffer
    from bake import Close
    from refviews import load_views

    front_view = Close(load_views()["front"])
    uv, depth = front_view.project(v)
    scalp = zbuffer(uv, depth, head["T"], (front_view.h, front_view.w))[0]
    iy, ix = ndimage.distance_transform_edt(~np.isfinite(scalp), return_distances=False, return_indices=True)
    scalp = ndimage.gaussian_filter(scalp[iy, ix], 2.1)
    u, w = front_view.project(h)[0].T
    d = ndimage.map_coordinates(scalp, [w, u], order=1)
    limit = np.interp(
        u,
        [115, 138, 147, 164, 183, 205, 225, 255, 302, 332, 357, 373, 388, 399, 423],
        [300, 254, 212, 187, 172, 151, 144, 134, 130, 131, 143, 165, 204, 276, 323],
    )
    depth_mask = ease((-h[:, 2] - 0.048) / 0.032) * ease((h[:, 1] - 1.635) / 0.035)
    # Set a narrow recessed bevel below the first visible individual strands.
    reach = limit - w
    depth_limit = d + 0.0026 - 0.019 * ease((reach + 3) / 39)
    h[:, 2] += depth_mask * np.maximum(depth_limit - h[:, 2], 0)
    h[:, 2] += 0.006 * falloff(u, w, 150, 178, 22, 16) * ease((-h[:, 2] - 0.035) / 0.032)
    h[:, 0] += (
        0.003
        * ease((-h[:, 0] - 0.057) / 0.021)
        * ease((-0.036 - h[:, 2]) / 0.030)
        * ease((h[:, 1] - 1.607) / 0.030)
    )
    # Low ridges follow the crown and taper into the sides and nape.
    n = vertex_normals(h, hair["T"])
    phase = 482 * (y + 0.41 * x + 0.20 * z) + 2.1 * np.sin(80 * x + 20 * z)
    h += n * (0.00057 * np.sin(phase) + 0.00029 * np.cos(phase * 1.71))[:, None]
    h[:, 1] += (1.73515 - h[:, 1].max()) * ease((h[:, 1] - 1.681) / (h[:, 1].max() - 1.681))


def bake_details(parts):
    """Transfer the hair, ear folds, throat and open shirt from the matching panels."""
    import cv2
    from PIL import Image
    from bake import Close
    from refviews import load_views
    from raster import zbuffer

    views = load_views()
    portrait = Close(views["front"])
    side, back = views["side"], views["back"]

    def photo(view, q, image=None):
        uv, _ = view.project(q)
        u = (uv.astype(np.float32) - 0.5).reshape(-1, 1, 2)
        # OpenCV remap limits each destination dimension to 32766 samples.
        img = view.image if image is None else image
        return np.concatenate(
            [
                cv2.remap(img, x, None, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)[:, 0]
                for x in np.array_split(u, 1 + len(u) // 24000)
            ]
        )

    def hair_photo(view, name):
        mask = np.asarray(Image.open("hair_" + name + ".png")) > 155
        mask = ndimage.binary_erosion(mask, iterations=2 if name == "close" else 1)
        im = view.image
        mask &= (im[:, :, 0] - im[:, :, 2] < 0.022) & (im.mean(2) < 0.38)
        ix = ndimage.distance_transform_edt(~mask, return_distances=False, return_indices=True)
        return im[tuple(ix)]

    skin = np.asarray(Image.open("tex_skin.png")).copy()
    cloth = np.asarray(Image.open("cloth_base.png")).copy()
    for key, dst in [("head", skin), ("hair", skin), ("jacket", cloth)]:
        part = parts[key]
        uv = part["uv"] * [len(dst), -len(dst)] + [0, len(dst)]
        faces = part["Tuv"]
        V = part["V"][part["vmap"]]
        tri = V[faces]
        if key == "head":
            keep = tri[:, :, 1].max(1) > 1.37
        elif key == "hair":
            keep = np.ones(len(tri), bool)
        else:
            keep = (tri[:, :, 2].min(1) < -0.014) & (tri[:, :, 1].max(1) > 1.18)
        faces = faces[keep]
        _, ids, weights = zbuffer(uv, np.zeros(len(uv)), faces, dst.shape[:2])
        mask = ids >= 0
        q = (V[faces[ids[mask]]] * weights[mask, :, None]).sum(1)
        x, y, z = q.T
        val = dst[mask].astype(np.float32) / 255

        def blend(rgb, w):
            val[:] += (rgb - val) * w[:, None]

        if key == "hair":
            f = photo(portrait, q, hair_photo(portrait, "close"))
            s = photo(side, q, hair_photo(side, "side"))
            b = photo(back, q, hair_photo(back, "back"))
            blend(s, 0.20 * np.ones(len(x)))
            blend(b, 0.25 * ease((z - 0.021) / 0.057))
            blend(
                f,
                ease((0.007 - z) / 0.042)
                * (1 - 0.76 * ease((abs(x) - 0.053) / 0.027) * ease((z + 0.074) / 0.035)),
            )
        elif key == "head":
            ears = ease((abs(x) - 0.061) / 0.014) * ease((z + 0.053) / 0.020) * ease((0.011 - z) / 0.013)
            ears *= ease((1.630 - y) / 0.024) * ease((y - 1.538) / 0.024)
            # Continue the cheek into the ear without projecting the front
            # outline onto the side of the neck.
            profile = photo(side, q)
            cheek = ease((abs(x) - 0.045) / 0.019) * ease((z + 0.090) / 0.036) * ease((0.012 - z) / 0.023)
            cheek *= ease((y - 1.475) / 0.042) * ease((1.666 - y) / 0.030)
            cheek *= ease((profile[:, 0] - profile[:, 2] - 0.014) / 0.039)
            blend(profile, np.maximum(ears * 0.88, cheek * 0.80))
            f = photo(portrait, q)
            blend(f, ease((y - 1.643) / 0.016) * ease((-0.037 - z) / 0.042) * ease((0.076 - abs(x)) / 0.009))
            blend(f, 0.77 * ears * ease((0.004 - z) / 0.026) * ease((abs(x) - 0.070) / 0.010))
            # The open collar and neck share an edge. Their source colours
            # must meet there even though they use separate texture atlases.
            blend(f, ease((1.518 - y) / 0.031) * ease((0.001 - z) / 0.026))
        else:
            front = ease((y - 1.206) / 0.028) * ease((-0.019 - z) / 0.039) * ease((0.151 - abs(x)) / 0.027)
            blend(photo(portrait, q), front * 0.96)
        # Extend the new colours into the UV padding for mip filtering.
        dst[mask] = np.clip(np.rint(255 * val), 0, 255).astype(np.uint8)
        outside = ndimage.binary_dilation(mask, iterations=3) & ~mask
        iy, ix = ndimage.distance_transform_edt(~mask, return_distances=False, return_indices=True)
        dst[outside] = dst[iy[outside], ix[outside]]
    Image.fromarray(skin).save("tex_skin.png")
    Image.fromarray(cloth).save("tex_cloth.png")
