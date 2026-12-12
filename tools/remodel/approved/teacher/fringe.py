"""Thin 3-D locks swept along the R06 parting, temples, sideburns and nape."""

import numpy as np
from scipy import ndimage

# Cubic centre lines marked on the portrait and side-view panels. The last
# two columns are the spread in image pixels and the median tone of a lock.
CREST = (
    ((319, 72), (296, 52), (256, 53), (204, 82), 5, 0.020),
    ((334, 85), (311, 53), (277, 55), (225, 74), 7, 0.014),
    ((327, 93), (331, 43), (267, 43), (187, 92), 6, 0.019),
    ((340, 104), (328, 70), (291, 53), (252, 64), 6, 0.012),
    ((338, 103), (354, 77), (394, 95), (413, 146), 5, 0.016),
)
PORTRAIT = (
    ((344, 88), (330, 42), (282, 46), (239, 56), 5, 0.020),
    ((340, 93), (352, 47), (312, 39), (260, 63), 7, 0.013),
    ((330, 120), (371, 88), (403, 149), (410, 193), 7, 0.016),
    ((151, 183), (124, 202), (109, 238), (130, 287), 6, 0.040),
    ((338, 110), (366, 53), (299, 31), (219, 72), 6, 0.014),
    ((339, 91), (344, 38), (257, 36), (188, 88), 8, 0.021),
    ((329, 78), (309, 42), (245, 50), (159, 115), 6, 0.015),
    ((330, 115), (348, 74), (375, 83), (404, 130), 5, 0.021),
    ((329, 88), (317, 26), (223, 69), (169, 109), 8, 0.016),
    ((346, 107), (311, 49), (203, 83), (144, 133), 9, 0.013),
    ((338, 106), (287, 59), (185, 98), (129, 166), 9, 0.012),
    ((331, 111), (284, 72), (171, 150), (153, 189), 7, 0.009),
    ((314, 107), (231, 85), (210, 152), (177, 182), 8, 0.009),
    ((298, 118), (240, 103), (234, 153), (211, 175), 7, 0.011),
    ((206, 92), (151, 130), (116, 135), (98, 191), 9, 0.014),
    ((166, 136), (112, 155), (99, 194), (111, 254), 7, 0.023),
    ((148, 162), (119, 192), (100, 248), (123, 286), 6, 0.027),
    ((144, 178), (111, 256), (123, 301), (136, 323), 3, 0.020),
    ((346, 111), (394, 66), (432, 187), (430, 221), 6, 0.014),
    ((335, 117), (393, 79), (414, 171), (433, 209), 6, 0.012),
    ((346, 126), (396, 120), (425, 202), (423, 268), 11, 0.015),
    ((358, 144), (397, 164), (436, 245), (406, 290), 8, 0.022),
    ((379, 186), (393, 210), (413, 252), (404, 318), 4, 0.019),
)
PROFILE = (
    ((113, 49), (110, 63), (126, 67), (156, 68), 3.6, 0.014),
    ((116, 55), (114, 79), (152, 65), (166, 91), 3.7, 0.019),
    ((113, 68), (127, 85), (157, 71), (165, 98), 3.7, 0.029),
    ((122, 76), (123, 83), (127, 94), (125, 102), 2.4, 0.024),
    ((153, 36), (185, 41), (196, 65), (199, 85), 3.8, 0.015),
    ((131, 31), (141, 60), (163, 65), (195, 76), 3.0, 0.012),
    ((159, 81), (177, 92), (177, 110), (167, 136), 3.4, 0.016),
    ((149, 42), (168, 76), (191, 64), (191, 105), 3.3, 0.012),
)


BACK = (
    ((174, 34), (185, 9), (224, 49), (229, 70), 3.3, 0.015),
    ((173, 35), (157, 23), (129, 56), (142, 80), 3.1, 0.020),
    ((174, 36), (161, 38), (135, 63), (167, 98), 3.2, 0.015),
    ((187, 34), (194, 63), (185, 64), (177, 90), 3.5, 0.017),
    ((195, 38), (226, 57), (214, 83), (210, 109), 4.5, 0.013),
    ((151, 83), (170, 100), (190, 87), (196, 119), 3.8, 0.014),
)


def comb(parts, add_prim, first):
    from meshutil import vertex_normals
    from raster import zbuffer
    from bake import Close
    from refviews import load_views, with_right
    from paths import CFG

    views = with_right(load_views())
    portrait = Close(views["front"])
    rng = np.random.default_rng(106)
    V, T, C = [], [], []

    def grow(view, guides, count):
        frontal = view is portrait
        # Offset locks above the frontmost fitted scalp and hair triangles.
        layers = []
        for key in ("head", "hair"):
            part = parts[key]
            uv, d = view.project(part["V"])
            layers.append(zbuffer(uv, d, part["T"], (view.h, view.w))[0])
        depth = np.minimum(*layers)
        outside = ~np.isfinite(depth)
        iy, ix = ndimage.distance_transform_edt(outside, return_indices=True, return_distances=False)
        surface = ndimage.gaussian_filter(depth[iy, ix], 1.7 if frontal else 0.72)
        t = np.linspace(0, 1, 15)
        weights = np.column_stack(((1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t**3))
        for a, b, c, d, sigma, tone in guides:
            for index in range(count):
                path = np.array([a, b, c, d], float)
                path += rng.normal(0, sigma * 0.45, (4, 2)) + rng.uniform(-sigma, sigma, 2)
                xy = weights @ path
                deep = ndimage.map_coordinates(surface, xy[:, ::-1].T, order=1)
                if guides is CREST:
                    # A small outward bend follows the convex silhouette.
                    # Smoothing the depth alone would bury the central section.
                    deep -= 0.0021 * np.sin(t * np.pi)
                else:
                    deep = ndimage.gaussian_filter1d(deep, 0.64, mode="nearest")
                # Embed the root and lift the rest into a loose bundle.
                deep += 0.003 * (1 - t) ** 6 - rng.uniform(0.0009, 0.0038) * np.sin(t * 2.40)
                if frontal:
                    uv = xy @ view.R.T * view.s + view.t
                    f = view.front
                    P = np.column_stack(((f.cx - uv[:, 0]) / f.scale, (f.base - uv[:, 1]) / f.scale, deep))
                    normal = np.array([0.0, 0.0, -1.0])
                elif view.name == "back":
                    P = np.column_stack(
                        ((xy[:, 0] - view.cx) / view.scale, (view.base - xy[:, 1]) / view.scale, -deep)
                    )
                    normal = view.direction()
                else:
                    P = np.column_stack(
                        (
                            deep if view.name == "side" else -deep,
                            (view.base - xy[:, 1]) / view.scale,
                            (xy[:, 0] - view.cx) / view.scale,
                        )
                    )
                    normal = view.direction()
                tangent = np.gradient(P, axis=0)
                side = np.cross(tangent, normal)
                side /= np.maximum(np.linalg.norm(side, axis=1)[:, None], 1e-8)
                w = rng.uniform(0.00012, 0.00039) * (0.11 + 0.93 * np.sin(np.pi * t**0.66))
                if guides is CREST:
                    w *= 1.38
                off = len(V)
                rgb = np.clip(
                    tone * rng.uniform(0.82, 1.50) + 0.007 + (0.025 if index % 11 == 0 else 0), 0.010, 0.062
                )
                for i, point in enumerate(P):
                    V.extend([point + side[i] * w[i], point - side[i] * w[i]])
                    C.extend([[rgb * 15, 0.5]] * 2)
                    if i:
                        j = off + 2 * (i - 1)
                        T.extend([[j, j + 2, j + 1], [j + 1, j + 2, j + 3]])

    grow(portrait, PORTRAIT, 17)
    grow(views["side"], PROFILE, 10)
    grow(views["right"], PROFILE, 10)
    grow(views["back"], BACK, 10)
    grow(portrait, CREST, 18)
    V, T = np.asarray(V), np.asarray(T)
    crown = V[:, 1]
    top = np.clip((crown - 1.708) / (crown.max() - 1.708), 0, 1)
    crown += (CFG["height"] - crown.max()) * top**2
    W = np.tile(parts["eyes"]["W"][0], (len(V), 1))
    add_prim(V, vertex_normals(V, T), np.array(C), T, W, first)


def palette(work, add_image):
    """Use an sRGB ramp so runtime GLB loading retains each lock's colour."""
    from PIL import Image

    tone = np.linspace(0.0, 1.0 / 15, 128)[:, None] * np.array([0.90, 0.94, 1.0])
    pixels = np.maximum(0.0, 1.055 * tone ** (1 / 2.4) - 0.055)
    image = np.repeat(pixels[None, :, :], 8, axis=0)
    Image.fromarray(np.rint(image * 255).astype("uint8")).save(work + "fringe.png")
    return add_image(work + "fringe.png", "PNG")
