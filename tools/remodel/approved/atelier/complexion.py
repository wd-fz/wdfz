"""Blend overlapping skin and garment projections in rest millimetres."""

import numpy as np
from finish_mesh import bell, ease
from portrait.garment import bake

from .core import band, island


def even(a):
    skin = a.by_name("Skin")
    name = a.role
    # Average helix centres and the front of the tragus on the approved
    # heads. Keep the cap, flyaways, eyes, hands and neckline out of the bake.
    centres = {
        "lin": (3.0, 1587.0, -23.0, 73.0),
        "shen": (-5.5, 1576.0, -12.0, 70.0),
        "teacher": (0.0, 1586.0, -19.0, 69.0),
        "qiao": (0.0, 1581.0, -13.0, 68.0),
        "xu": (-2.0, 1565.0, -10.0, 68.0),
        "class_boy": (0, 1582, -49.0, 68.0),
        "class_girl": (0, 1550, -33.0, 66.0),
    }
    mid, cy, cz, rim = centres[name]

    def mix(P, source, normal):
        x, y, z, selected, nx, ny, nz, hair = P.T
        r = abs(x - mid)
        height = y - cy
        near = selected * band(height, -65, 46, 18) * ease((r - 49) / 19)
        outer = (
            near
            * band(z - cz, -29.0, 22.0, 13)
            * band(height, -39.0, 34.0, 12)
            * ease((r - rim + 5.0) / 10.0)
        )
        tone = source.copy()
        # Reduce the black hole produced by extending the ear's inner shadow
        # over the entire concha, and preserve the ridge as a lit edge.
        base = (
            np.array([153.0, 109.0, 95.0]) if name != "teacher" else np.array([151.0, 111.0, 102.0])
        )
        if name.startswith("class_"):
            base = np.array([99.0, 83.0, 78.0])
        cavity = bell(height, -2.0, 10.0) * bell(z, cz - 2.0, 8.7)
        rimlight = bell(r, rim + 11.0, 4.0) + bell(height, 19.0, 6.0) * 0.67
        helix = base + (-33.0 * cavity + 15.0 * rimlight - 7.6 * ny - 6.6 * nz)[:, None]
        t = 0.53 + 0.28 * ease((97.0 - source[:, 0]) / 58.0)
        tone += (outer * t)[:, None] * (helix - tone)
        if name == "shen":
            # At the edge of the front projection the valley follows a
            # diagonal line down the cheek. Lift it progressively into
            # the lateral skin, without brightening the whole face.
            track = 33.4 + (y - 1544.0) * 0.243
            weight = (
                bell(x, track, 9.3)
                * band(y, 1506.0, 1586.0, 19.0)
                * band(z, -126.0, -77.0, 14.0)
                * selected
            )
            weight *= ease((x - 19.0) / 6.0) * ease((-nz - 0.02) / 0.4)
            level = 138.0 + 0.27 * (y - 1554.0) - 11.0 * bell(y, 1578.0, 12.0)
            lift = np.clip(level - source.mean(axis=1), 0.0, 29.0)
            tone += weight[:, None] * (1.08 * lift[:, None] * [1.14, 1.0, 0.94] + [2.4, 0.2, 0.4])
        if name == "lin":
            # The outer bridge is already shaded. Keep the reflected
            # highlight confined to the tip and the dorsum.
            point = bell(x, 1, 4.1) * bell(y, 1577, 8.5) + 0.36 * bell(x, 2, 3.3) * bell(
                y, 1590, 12.0
            )
            tone += (point * ease((-z - 122) / 10) * 6.6)[:, None]
        if name == "class_boy":
            edge = (
                selected
                * band(height, -34.0, 37.0, 15.0)
                * band(z, -86.0, -17.0, 17.0)
                * ease((r - 63.0) / 15.0)
            )
            tone += (edge * 18.0)[:, None] * [1.17, 1.0, 0.95]
        if name == "xu":
            # Reduce the pale sheen on the crown, leaving a narrow part
            # and the specular highlight carried by the strand normals.
            parting = bell(x, -19.0 + (z + 95.0) * 0.073, 2.5)
            cut = hair * ease((y - 1605.0) / 62.0) * (1.0 - parting * 0.47)
            strength = np.maximum(source.mean(1) - 14.0, 0) * 0.76
            tone -= cut[:, None] * strength[:, None] * [0.94, 1.0, 1.03]
        elif name == "class_girl":
            # Fine breakup along the swept hairline over the temples.
            field = selected * ease((-z - 58.0) / 24.0) * band(y, 1597, 1668, 22)
            strand = x + 0.46 * np.sign(x) * (y - 1620.0) + 1.7 * np.sin(0.14 * y + 0.23 * x)
            split = bell(x, 0, 6.0)
            grey = tone.mean(1)
            field *= ease((93.0 - grey) / 30.0) * ease((grey - 7.0) / 13.0)
            lumen = 4.2 + 3.1 * np.sin(1.78 * strand) + 1.81 * np.sin(4.25 * strand) + 3.7 * split
            tone += (field * lumen)[:, None]
        return tone

    bake(a, skin, np.c_[island(skin), skin["NORMAL"], island(skin, 1)], mix)


def crown(a):
    # Diffuse the broad highlight on the opaque mass of hair. The finer
    # ribbons still carry narrow highlights. Only G encodes roughness.
    from io import BytesIO

    from boy.raster import zbuffer
    from PIL import Image

    p = a.by_name("Skin")
    slot = a.doc["textures"][
        a.mats["Skin"]["pbrMetallicRoughness"]["metallicRoughnessTexture"]["index"]
    ]["source"]
    data = a.g.image_bytes(slot)
    image = Image.open(BytesIO(data))
    pixels = np.array(image)
    tri = p["indices"]
    _, face, _ = zbuffer(
        p["TEXCOORD_0"] * image.size, np.zeros(len(p["POSITION"])), tri, image.size[::-1]
    )
    selected = (face >= 0) & island(p, 1)[tri[face, 0]]
    pixels[selected, 1] = 224
    buf = BytesIO()
    Image.fromarray(pixels).save(buf, format="PNG", optimize=True)
    a.changes[a.doc["images"][slot]["bufferView"]] = buf.getvalue()


def piping(a):
    from meshutil import vertex_normals
    from portrait import jersey, trainers
    from portrait.sportswear import panels

    _, p, reg, back, v, t, w = next(panels(a))
    fields = trainers.fields(p, a)
    fields[reg, :7] = np.column_stack(
        [np.ones(len(v)), *jersey.tracks(v, t), vertex_normals(v, t)]
    )[back]

    def replace(P, source, normal):
        x, y, z = P[:, :3].T
        # Front seam turns more steeply before meeting the hem. Leave the
        # original stitch endpoints, back seam and sleeve cuffs in place.
        fall = band(y, 1210, 1450, 26) * ease((-z - 13) / 21) * ease((abs(x) - 31) / 21)
        edge = jersey.FRONT(np.clip(y, jersey.Y[0], jersey.Y[-1]))
        roll = fall * ease((46.0 - abs(abs(x) - edge)) / 21.0) * (P[:, 3] > 0.5)
        take = roll > 0.001
        if not np.any(take):
            return source
        cloth = P[take].copy()
        depth = cloth[:, 1]
        side = np.sign(cloth[:, 0])
        from scipy.interpolate import PchipInterpolator

        displacement = PchipInterpolator(
            [1220, 1300, 1335, 1350, 1367, 1380, 1391, 1407, 1422, 1433, 1445],
            [0, -3, -14, -12, -8, -1, 7, 11, 13, 12, 0],
        )(depth)
        cloth[:, 0] -= side * (displacement + (side < 0) * 4.7 * bell(depth, 1398.0, 27.0))
        tmp = jersey.paint(cloth, source[take].copy(), normal)
        source[take] += roll[take, None] * (tmp - source[take])
        return source

    for normal in (False, True):
        bake(a, p, fields, replace, normal)
