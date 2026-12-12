"""Short tapered locks over the left forehead, with greying strands at the parting."""

import numpy as np


def comb(parts, add_prim, first):
    from meshutil import vertex_normals
    from raster import zbuffer
    from scipy.ndimage import gaussian_filter, map_coordinates, distance_transform_edt

    # Sample the swept surface in the frontal camera. Continue the depth over
    # the lower edge of the hair shell so that the locks taper onto the forehead.
    hair = parts["hair"]
    uv = (hair["V"][:, :2] * [-1, -1] + [0.1, 1.742]) * 4000
    depth = zbuffer(uv, hair["V"][:, 2], hair["T"], (480, 800))[0]
    nearest = distance_transform_edt(depth > -0.055, return_indices=True, return_distances=False)
    surface = gaussian_filter(depth[tuple(nearest)], 3)
    rng = np.random.default_rng(106)
    V, T, C = [], [], []
    for index in range(72):
        t = np.linspace(0.0, 1.0, 15)
        s = index / 72 + rng.uniform(-0.017, 0.017)
        # Coordinates in millimetres from the centreline, measured from front.
        x = -14 + 27 * s + (26 + 10 * s) * t + 3 * t * (1 - t)
        y = 1717 - 21 * s + t * 5 - (42 - 16 * s) * t * t + rng.uniform(-3, 3)
        x += rng.uniform(-2.0, 2.0) * t
        y += rng.uniform(-4.0, 4.0) * t
        z = map_coordinates(surface, [(1742 - y) * 4, (100 - x) * 4], order=1)
        z += 0.004 * (1 - t) ** 7 + 0.0025 * t**9 - rng.uniform(0.0018, 0.003) * np.sin(t * np.pi * 0.79)
        P = np.c_[x * 0.001, y * 0.001, z]
        d = np.gradient(P, axis=0)
        side = np.cross(d, np.array([0.0, 0.0, -1.0]))
        side /= np.linalg.norm(side, axis=1)[:, None]
        w = (0.20 + 0.85 * np.sin(np.pi * t**0.72)) * rng.uniform(0.00029, 0.00087) * (1 - 0.83 * t**4)
        off = len(V)
        rgb = rng.uniform(0.012, 0.027) if index % 13 else 0.059
        for i, point in enumerate(P):
            V += [point + side[i] * w[i], point - [0, 0, 0.00023], point - side[i] * w[i]]
            C += [[rgb * 15, 0.5]] * 3
            if i:
                for j in (0, 1):
                    a = off + (i - 1) * 3 + j
                    T.extend([[a, a + 1, a + 3], [a + 1, a + 4, a + 3]])
    V, T = np.asarray(V), np.asarray(T)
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
