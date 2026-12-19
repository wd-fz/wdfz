"""Cut the two-tone yoke, twin stripes, ribbed cuffs and folded collar in garment space."""

from io import BytesIO

import numpy as np
from boy.raster import zbuffer
from finish_mesh import bell, ease
from PIL import Image
from scipy.ndimage import distance_transform_edt
from scipy.spatial import cKDTree

from .atlas import encode
from .parts import piece
from .tone import mottle


def texture(a):
    dye = coating
    if a.role == "class_girl":
        from .girl_dye import garment

        dye = garment
    mat = "R05_casualsuit"
    p, w, g, r, _ = piece(a, mat, 2016)
    tri = w[g]
    # Sample the two faces of the newly folded collar, not the painted shadow
    # on the previous chest. Repaint the sleeve tapes in the same pass.
    points = np.vstack(
        [w, tri.mean(1), ((tri[:, [0, 1, 2]] + tri[:, [1, 2, 0]]) * 0.5).reshape(-1, 3)]
    )
    tree = cKDTree(points)
    src = a.source(p)
    pix = np.asarray(Image.open(BytesIO(a.g.image_bytes(src)))).copy()
    h, width = pix.shape[:2]
    uv = p["TEXCOORD_0"] * [width, h]
    _, f, bar = zbuffer(uv, np.zeros(len(uv)), p["indices"], (h, width))
    used = f >= 0
    mask = np.zeros((h, width), bool)
    for count in [4910, 2016]:
        _, _, _, r, _ = piece(a, mat, count)
        active = r[p["indices"][:, 0]]
        m = used & active[f]
        q = np.einsum("ij,ijk->ik", bar[m], p["POSITION"][p["indices"][f[m]]].astype(float) * 1000)
        old = pix[m].astype(float)
        raw = dye(q, old, tree, count)
        fixed = np.clip(np.rint(raw), 0.0, 255.0).astype(np.uint8)
        mask[m] = np.any(fixed != old, axis=1)
        pix[m] = fixed
    dist, near = distance_transform_edt(~used, return_indices=True)
    clear = (dist > 0) & (dist < 5.5)
    rr = tuple(near[:, clear])
    outside = pix[clear]
    allowed = mask[rr]
    outside[allowed] = pix[rr][allowed]
    pix[clear] = outside
    encode(a, src, pix)


def coating(q, old, tree, count):
    x, y, z = q.T
    u = abs(x)
    p, m, d = mottle(x, y, z)
    grain = np.cos(x * 3.7 + y * 0.51 - z * 0.34) + 0.84 * np.sin(0.75 * x + 4.27 * y + 1.41 * z)
    if count == 4910:
        old = dye_jacket(q, old, p, m, d, grain)
        near = (y > 1337.0) & (u < 169.0) & (z < -8.0)
        gap = np.full(len(q), 1.0e3)
        ix = np.zeros(len(q), int)
        gap[near], ix[near] = tree.query(q[near])
        depth = tree.data[ix, 1] - y
        shoulder = ease((169.0 - u) / 30.0)
        reach = ease((y - 1337.0) / 31.0) * ease((-z - 8.0) / 44.0)
        where = reach * shoulder
        shadow = (
            1.0
            - 0.52 * np.exp(-gap / 25.0)
            - 0.24 * bell(gap, 0.0, 19.0) * ease((depth + 6.0) / 12.0)
        )
        # Small transverse folds are still visible beneath the facing.
        zip_x = x + 4.27
        crease = bell(abs(zip_x), 17.0 + 0.38 * (1387.0 - y), 7.8)
        fold = 4.5 * np.cos(0.071 * y + 0.102 * x - 0.076 * z + d * 0.28) + 2.5 * np.sin(
            0.22 * x + 0.11 * z + 0.024 * y
        )
        value = 137.6 + 2.39 * p + 3.97 * m + 3.85 * d + 1.44 * grain + fold
        value -= 10.0 * crease + 21.0 * bell(zip_x, 0.0, 11.6)
        value -= 15.0 * ease((y - 1412.0) / 51.0)
        target = value[:, None] * np.array([1.0, 0.997, 1.011]) * shadow[:, None]
        dye = target + np.clip(old - target, -28.0, 30.0) * 0.09
        return old + where[:, None] * (dye - old)
    exposed = ease((-z - 38.0) / 49.0) + 0.42 * ease((u - 83.0) / 35.0)
    worn = np.maximum(p + 0.31 * m + 0.26 * d - 1.21, 0.0) ** 1.6
    v = 1.68 * p + 1.77 * m + 2.41 * d + 1.22 * grain + 3.9 * exposed + 4.8 * worn
    v += 1.6 * np.sin(0.54 * x + 0.73 * z - y * 0.2)
    v -= 8.0 * ease((77.0 - u) / 30.0) * ease((z + 83.0) / 26.0)
    base = np.clip(np.array([24.0, 29.0, 41.0]) + v[:, None], 10.0, 82.0)
    return base + np.clip(old - base, -19.0, 21.0) * 0.3


def dye_jacket(q, old, p, m, d, grain):
    """Continue the yoke and each woven sleeve tape in rest-space millimetres."""
    from scipy.interpolate import PchipInterpolator

    x, y, z = q.T
    u = abs(x)
    side = ease((u - 98.0) / 53.0)
    arm = ease((u - 142.0) / 52.0)
    # Remove the original half-stripe projected onto the ribcage.
    warp = 0.092 * y + 0.076 * z - 0.021 * u
    rib = 1.5 * np.sin(1.68 * x + 0.9 * z) + 1.16 * np.cos(1.37 * z - 0.68 * y)
    wear = np.maximum(0.0, 1.38 * m + 0.54 * p + d * 0.54 - 1.8) ** 1.67
    wrinkle = np.sin(warp + 0.43 * m + 0.9 * np.cos(0.08 * z - 0.05 * y))
    folds = 2.74 * wrinkle + 1.71 * np.cos(0.179 * y + 0.028 * z + 1.2 * np.sin(0.115 * z))
    paint = 1.45 * p + 2.4 * m + 1.34 * d + 1.13 * grain + 0.73 * rib
    elbow = bell(y, 1033.0, 115.0)
    wrinkle = 2.81 * arm * elbow * np.sin(0.077 * y - 0.037 * z + 0.067 * x + 0.57 * p)
    wrinkle += arm * elbow * 2.2 * np.cos(0.113 * y + 0.058 * z - 0.017 * x + 1.1 * m)
    sleeve = 0.52 * paint + 0.82 * folds + wear * (0.92 + 1.17 * bell(y, 952.0, 105.0)) + wrinkle
    navy = np.array([23.0, 26.0, 35.0]) + sleeve[:, None]
    amount = side * ease((1273.0 - y) / 72.0)
    spike = ease((old[:, 1] - 38.0) / 25.0)
    # At rest the sleeve falls slightly in front of the hip.
    dim = 0.77 * amount + 0.14 * arm
    ink = old + (navy - old) * np.clip(dim + 0.71 * amount * spike, 0.0, 1.0)[:, None]
    yoke = 1323.0 + 16.0 * ease(u / 112.0) - 94.0 * ease((u - 133.0) / 93.0)
    yoke += arm * (0.33 * z + 0.092 * (u - 231.0) - 3.4 + 1.8 * np.sign(x))
    yoke += 1.28 * np.sin(0.053 * u + 0.017 * z)
    h = y - yoke
    # Soft folds survive the seam on both cloth panels.
    tone = 111.0 + 1.1 * paint + 1.06 * folds + 5.0 * np.sin(0.127 * x - 0.04 * y)
    shoulder = bell(abs(x), 186.0, 34.0)
    tone += shoulder * (7.0 * np.sin(0.205 * x + 0.062 * z + 0.013 * y) - 8.0 * bell(u, 167.0, 3.0))
    tone += 1.74 * np.cos(0.17 * x + 0.13 * z + 0.04 * y)
    target = np.array([0.4, 0.2, -1.5]) + tone[:, None]
    mix = ease((h + 1.4) / 2.8)
    smock = navy + mix[:, None] * (target - navy)
    stripe = PchipInterpolator(
        [879.0, 928.0, 997.0, 1082.0, 1180.0, 1240.0, 1333.0, 1374.0, 1421.0, 1475.0],
        [-36.0, -35.0, -24.0, -10.0, -3.0, -7.0, -14.0, -16.0, -27.0, -34.0],
    )
    centre = stripe(y) + 2.7 * np.sin(0.023 * y + np.sign(x) * 0.65)
    band = abs(z - centre)
    outside = ease((u - 191.0 + 87.0 * ease((y - 1328.0) / 109.0)) / 31.0)
    reach = ease((y - 925.0) / 12.0) * outside
    gap = abs(band - 12.6)
    tape = ease((6.21 - gap) / 1.85) * reach
    stitch = bell(gap, 6.1, 1.38) * reach
    smock -= 0.148 * bell(h, 0.0, 3.0)[:, None] * smock
    detail = ease((y - 1186.0) / 45.0) * ease((1439.0 - y) / 61.0)
    rebuild = np.maximum(detail * (0.25 + 0.75 * side), ease((u - 168.0) / 49.0) * 0.66)
    # Keep a little of the broad wrinkling and shadow on the inner arm.
    diffuse = np.clip(old[:, 1] - 26.0, -13.0, 12.0)
    smock += (0.51 * (1.0 - mix) * diffuse * (1.0 - 0.81 * reach))[:, None]
    smock *= 1.0 - 0.126 * bell(h, 4.0, 0.87)[:, None]
    smock *= 1.0 + 0.118 * bell(h, 7.4, 1.1)[:, None]
    ink += rebuild[:, None] * (smock - ink)
    ink += reach[:, None] * ease((32.0 - band) / 7.0)[:, None] * (smock - ink)
    ink += tape[:, None] * ((target * (1.0 - mix[:, None]) + navy * mix[:, None]) - ink)
    ink -= stitch[:, None] * ink * 0.29
    cuff = arm * ease((944.0 - y) / 11.0)
    ink *= 1.0 - cuff[:, None] * (0.148 + 0.09 * np.cos(2.11 * z + 1.37 * x))[:, None]
    return ink
