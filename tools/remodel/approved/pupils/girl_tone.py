"""Shade face and eyes across UV splits using the assembled mesh and baked occlusion."""

from io import BytesIO

import numpy as np
from boy.raster import zbuffer
from finish_mesh import bell, ease
from meshutil import adjacency
from PIL import Image
from portrait.crew import boundaries
from scipy.ndimage import distance_transform_edt
from scipy.sparse.csgraph import dijkstra

from pupils.tone import mottle, sclera

from .atlas import encode


def mix(a, b, w):
    return a + np.clip(w, 0.0, 1.0)[:, None] * (b - a)


def face(coord, old):
    x, y, z, ao, depth = coord.T
    a = abs(x + 0.7)
    p, m, b = mottle(x, y, z)
    fine = 1.8 * p + 1.63 * m + 1.11 * b
    front = ease((-z - 95.0) / 20.0)
    turn = ease((z + 119.0) / 29.0) * ease((a - 29.0) / 18.0)
    # Skull and neck are no longer covered by the shadow of the old raised sleeve.
    jaw = bell(y, 1501.0, 20.0) * bell(z, -71.0, 33.0)
    cheek = bell(y, 1540.0, 32.0) * ease((-z - 56.0) / 48.0)
    cord = bell(z, -53.0 - 0.55 * (1492.0 - y), 8.95) * ease((1500.0 - y) / 33.0)
    value = 63.0 + 9.81 * ease((y - 1458.0) / 57.0) + 10.8 * cheek + 8.27 * jaw + fine
    value += 6.5 * cord - 8.3 * bell(z, -27.0, 11.4) * ease((1514.0 - y) / 36.0)
    value -= 7.16 * bell(y + 0.42 * (z + 83.0), 1471.0, 13.0) * ease((-z - 32.0) / 35.0)
    value -= 10.4 * bell(y, 1555.0, 17.0) * bell(z, -90.0, 24.0) + 8.3 * bell(y, 1563.0, 23.0)
    value -= 11.4 * ease((z + 32.0) / 26.0)
    ear = (
        ease((a - 55.0) / 11.0)
        * ease((y - 1513.0) / 18.0)
        * ease((1598.0 - y) / 19.0)
        * ease((-z - 9.0) / 16.0)
        * ease((z + 80.0) / 16.0)
    )
    value += ear * (7.8 + 6.3 * bell(y, 1530.0, 13.0) - 8.4 * bell(z, -47.0, 11.0))
    value -= 13.8 * ease((1456.0 - y) / 19.0) + 14.6 * ease((1432.0 - y) / 20.0)
    value += 5.3 * bell(a, 23.0, 10.0) * ease((1477.0 - y) / 31.0)
    tissue = np.array([5.15, -0.25, -0.56]) + value[:, None]
    tissue += ear[:, None] * [4.7, -0.68, 0.52]
    blend = turn * ease((1649.0 - y) / 64.0) * ease((1512.0 - z - y * 0.97) / 67.0)
    blend = np.maximum(blend, 0.976 * ease((1482.0 - y) / 27.0) * ease((z + 110.0) / 24.0))
    base = mix(old, tissue, blend)
    # Keep the folds around the eyes but reduce the white seam on the raised nostril.
    u = x + 3.3
    alar = bell(abs(u), 12.5, 6.4) * bell(y, 1527.0, 7.2) * ease((-z - 125.0) / 8.0)
    hole = bell(abs(u), 8.0, 3.8) * bell(y, 1522.0, 2.42) * bell(z, -133.0, 6.0)
    nose = (
        np.array([7.7, -1.8, -0.84])
        + (101.0 + fine * 1.31 + 3.3 * bell(y, 1528.0, 5.0) - 3.5 * (u < 0.0))[:, None]
    )
    base = mix(base, nose, alar * 0.94)
    roll = bell(x, -19.39, 6.1) * bell(y, 1529.1, 6.81) * ease((-z - 121.0) / 8.0)
    base = mix(base, np.array([6.0, -0.9, 0.3]) + (74.0 + fine * 1.29)[:, None], roll * 0.97)
    # Keep the lit side of the crease from being baked into the nasal wing.
    base -= np.array([11.0, 11.0, 11.0]) * roll[:, None] * bell(y, 1530.0, 3.35)[:, None]
    base -= hole[:, None] * [18.0, 17.0, 16.0]
    corner = bell(x, -31.0, 6.4) * bell(y, 1501.0, 8.0) * ease((-z - 97.0) / 13.0)
    lip = bell(x + 6.0, 0.0, 28.0) * bell(y + 0.27 * x, 1497.0, 8.0) * ease((-z - 106.0) / 8.0)
    split = bell(x, -6.0, 21.0) * bell(y + 0.27 * x, 1505.6, 3.88) * front
    blush = (
        np.array([12.7, -0.9, 6.8])
        + (67.0 + fine * 1.5 + 2.1 * np.sin(3.0 * x + 0.62 * y))[:, None]
    )
    base = mix(base, blush, 0.62 * corner + 0.56 * split)
    base += np.array([3.9, -0.8, 1.8]) * lip[:, None]
    # Lose the hard rim where the moist inner lip rolls back towards the teeth.
    edge = 1494.8 + 9.4 * ease((14.0 - x) / 40.0)
    line = bell(y - edge, 0.0, 5.26) * ease((37.0 - abs(x + 5.0)) / 12.0) * ease((-z - 83.0) / 29.0)
    recess = ease((z + 122.0 + 0.016 * (x + 7.0) ** 2) / 6.0) * line
    base = mix(base, [41.0, 26.0, 31.0] + fine[:, None], 0.54 * recess)
    vermilion = (
        bell(y - edge, -6.4, 3.23) * ease((30.0 - abs(x + 4.0)) / 9.0) * ease((-z - 109.0) / 9.0)
    )
    base += vermilion[:, None] * [4.7, 0.23, 2.81]
    base += alar[:, None] * [6.4, 5.3, 4.6]
    base -= hole[:, None] * [10.0, 8.0, 9.0]
    # Local occlusion comes from the assembled head, including the eye dome.
    strength = 0.34 + 0.23 * turn + 0.35 * ear + 0.26 * corner + 0.26 * alar
    base *= np.clip(1.0 - strength * ao, 0.36, 1.0)[:, None]
    # The inner return uses the original skin UVs. Meet the separate
    # lining at its colour, including when seen from a glancing angle.
    inner = ease((4.32 - depth) / 2.94)
    shade = 0.99 - 0.42 * ease((depth - 1.0) / 3.3)
    base = mix(
        base, np.array([30.0, 21.0, 23.0]) + (fine * 0.46 + 2.5 * depth)[:, None], inner * shade
    )
    return np.clip(base, 6.0, 183.0)


def iris(q):
    return sclera(q, [[-30.94, 1567.93, -118.3], [29.97, 1566.39, -119.9]]) * 1.24


def repaint(a, source, ao):
    p = a.by_name("Skin")
    eye = a.by_name("high-poly")
    src = a.source(p)
    pix = np.asarray(Image.open(BytesIO(a.g.image_bytes(src)))).copy()
    h, w = pix.shape[:2]

    def pixels(k):
        tex = k["TEXCOORD_0"] * [w, h]
        return zbuffer(tex, np.zeros(len(tex)), k["indices"], (h, w))[1:]

    f, b = pixels(p)
    used = f >= 0
    mask = np.zeros_like(used)
    _, _, faces, r, iv = source
    rim = boundaries(faces)
    verts = np.empty((int(iv.max()) + 1, 3))
    verts[iv] = p["POSITION"][r] * 1000.0
    aperture = rim[verts[rim, 1] > 1460.0]
    if len(aperture) != 46:
        raise ValueError("lip boundary")
    depth = dijkstra(adjacency(faces, len(verts)), unweighted=True, indices=aperture, min_only=True)
    at = np.zeros((len(p["POSITION"]), 5))
    at[:, :3] = p["POSITION"] * 1000
    at[r, 3] = ao[iv]
    at[r, 4] = depth[iv]
    m = used & r[p["indices"][f, 0]]
    for off in range(0, h, 136):
        band = slice(off, off + 136)
        valid = m[band]
        if not valid.any():
            continue
        q = np.einsum("ij,ijk->ik", b[band][valid], at[p["indices"][f[band][valid]]])
        old = pix[band][valid]
        result = np.clip(np.rint(face(q, old.astype(float))), 0.0, 255.0).astype(np.uint8)
        mask[band][valid] = np.any(result != old, axis=1)
        pix[band][valid] = result
    f, b = pixels(eye)
    m = (f >= 0) & ~used
    q = np.einsum("ij,ijk->ik", b[m], eye["POSITION"][eye["indices"][f[m]]].astype(float) * 1000)
    pix[m] = np.rint(iris(q)).astype(np.uint8)
    mask |= m
    dist, near = distance_transform_edt(~(used | m), return_indices=True)
    clear = (dist > 0) & (dist < 6)
    rr = tuple(near[:, clear])
    outside = pix[clear]
    allowed = mask[rr]
    outside[allowed] = pix[rr][allowed]
    pix[clear] = outside
    encode(a, src, pix)
