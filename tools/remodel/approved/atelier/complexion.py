"""Blend overlapping skin and garment projections in rest millimetres."""

import numpy as np
from finish_mesh import bell, ease, unit
from portrait.garment import bake

from .core import band, island


def locks(x, y, z):
    """Map the part and curved layers of the bob once for colour and normals."""
    part = x + 17.5 - (z + 94.0) * 0.084
    arc = np.arctan2(z + 3.0, np.maximum(10.0, y - 1576.0)) * 117.0
    r = np.hypot(part, 1.0)
    ratio = np.tanh(arc / 52.0)
    comb = arc + (0.48 * r - 0.013 * r * r - 2.0 * np.cos(part * 0.12)) * ratio
    comb += (
        1.4 * np.sin(0.133 * arc + 0.048 * x)
        + 0.68 * np.cos(0.17 * part + 0.081 * arc)
        + 0.82 * np.sin(0.23 * arc - 0.063 * x)
    )
    grad = (0.48 * part / r - 0.026 * part + 0.24 * np.sin(part * 0.12)) * ratio
    amplitude = (
        np.sin(0.93 * comb + 0.8 * np.sin(0.23 * part)) * 0.25
        + np.cos(1.77 * comb + 0.07 * part) * 0.41
        + np.sin(2.63 * comb + 0.05 * x) * 0.55
    )
    return part, arc, comb, grad, amplitude


def polish(a, skin):
    from scipy.spatial import cKDTree

    # Blend the lateral cheek into the mandibular angle. Work in millimetres
    # across UV cuts and omit the pinna, hair, eyes and inside of the mouth.
    v = skin["POSITION"].astype(float) * 1000.0
    x, y, z = v.T
    n = skin["NORMAL"].astype(float)
    m = island(skin)
    mid = -5.5 if a.role == "shen" else 3.0
    q = abs(x - mid)
    side = np.sign(x - mid)
    cheek = band(y, 1472.0, 1589.0, 23.0) * band(z, -113.0, 2.0, 29.0) * ease((q - 26.0) / 19.0)
    cheek *= 1.0 - ease((q - 54.0) / 16.0) * ease((z + 58.0) / 26.0)
    group = (
        m
        & (q > 20.0)
        & (y > 1445.0)
        & (y < 1600.0)
        & (z < 18.0)
        & (z > -127.0)
        & (n[:, 0] * side > 0.32)
    )
    i = np.where(group & (cheek > 0.0))[0]
    j = np.where(group)[0]
    d, k = cKDTree(v[j]).query(v[i], k=78)
    w = np.exp(-0.5 * (d / 12.5) ** 2)
    w *= ease((np.einsum("ij,ikj->ik", n[i], n[j[k]]) - 0.30) / 0.48)
    target = unit(np.einsum("ik,ikj->ij", w, n[j[k]]))
    n[i] = unit(n[i] + (0.94 * cheek[i, None]) * (target - n[i]))
    skin["NORMAL"][:] = n
    if "TANGENT" in skin:
        t = skin["TANGENT"][:, :3]
        t[i] = unit(t[i] - n[i] * (t[i] * n[i]).sum(1)[:, None])


def even(a):
    skin = a.by_name("Skin")
    if a.role in ("lin", "shen"):
        polish(a, skin)
    if a.role in ("lin", "shen", "qiao", "xu"):
        skin_finish(a)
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
            part, arc, comb, _, _ = locks(x, y, z)
            sheen = bell(abs(part), 27.0 + 0.1 * z, 24.0) * bell(arc, -76.0, 62.0)
            variation = (
                np.sin(comb * 2.1 + 0.06 * part) * 4.2 + np.cos(comb * 3.77 + part * 0.16) * 3.4
            )
            variation += np.sin(comb * 0.80 + 0.65 * np.sin(0.37 * comb)) * 3.0
            dark = 11.0 + variation * (0.8 + sheen) + 11.5 * sheen + 16.0 * bell(part, 0.0, 1.1)
            replaced = dark[:, None] * [1.21, 0.97, 1.0] + np.minimum(source, 52.0) * 0.12
            cut = hair * ease((y - 1613.0) / 56.0)
            tone += cut[:, None] * (replaced - tone)
        elif name == "class_girl":
            # Fine breakup along the swept hairline over the temples.
            field = selected * ease((-z - 58.0) / 24.0) * band(y, 1597, 1668, 22)
            strand = x + 0.46 * np.sign(x) * (y - 1620.0) + 1.7 * np.sin(0.14 * y + 0.23 * x)
            split = bell(x, 0, 6.0)
            grey = tone.mean(1)
            field *= ease((93.0 - grey) / 30.0) * ease((grey - 7.0) / 13.0)
            lumen = 4.2 + 3.1 * np.sin(1.78 * strand) + 1.81 * np.sin(4.25 * strand) + 3.7 * split
            tone += (field * lumen)[:, None]
        # Reserve the throat below the mandible. Follow the neck columns
        # with the jaw occlusion and the paired sternocleidomastoid muscles.
        # Use bind coordinates, so a turn cannot slide shading along the UV.
        jaw, depth, collar, density = {
            "lin": (1484, -79, 1420, 1.0),
            "shen": (1482, -76, 1403, 1.0),
            "qiao": (1479, -56, 1403, 0.82),
            "xu": (1461, -48, 1401, 0.74),
            "teacher": (1497, -78, 1407, 0.87),
            "class_boy": (1464, -83, 1408, 0.44),
            "class_girl": (1461, -91, 1405, 0.54),
        }[name]
        under = ease((z - depth + 16.0) / 26.0)
        throat = selected * ease((jaw + 29.0 - y) / 33.0) * ease((69.0 - r) / 16.0) * under
        throat *= ease((22.0 - z) / 58.0)
        h = np.clip((y - collar) / (jaw - collar), 0.0, 1.0)
        lateral = r - (9.0 + 28.0 * h)
        ridge = 9.7 * bell(lateral, 0, 7.5) - 10.8 * bell(lateral, 10.0, 7.3)
        hollow = -9.0 * bell(r, 0.0, 8.0) * bell(h, 0.30, 0.20)
        tendon = (ridge + hollow) * ease((y - collar + 2.0) / 32.0)
        glottis = 7.3 * bell(r, 0.0, 8.0) * (bell(h, 0.62, 0.13) - bell(h, 0.49, 0.10))
        if name in ("qiao", "xu", "class_girl"):
            glottis *= 0.27
        fall = -24.0 * bell(y, jaw + 6.0 - 0.24 * r, 31.0) - 5.0 * bell(y, collar - 1.0, 17.0)
        light = 14.2 * bell(h, 0.43, 0.53) * bell(r, 12.0, 26.0)
        tone += (throat * density * (tendon + glottis + fall + light))[:, None] * [1.08, 1.0, 0.96]
        # The ear rim used to inherit almost full facial value even where
        # it turns under the hair. Model the helix shadow inside the lip
        # and keep the lower lobe free of the shadow cast by the temple.
        ear = (
            near
            * band(height, -40.0, 34.0, 8.0)
            * band(z - cz, -30.0, 26.0, 9.0)
            * ease((r - rim + 4.0) / 10.0)
        )
        fossa = bell(r, rim + 7.0 + height * 0.11, 3.7) * bell(height, 1.0, 17.0)
        shade = 11.0 + 21.0 * ease((height + 11.0) / 28.0) + 31.0 * fossa
        shade += 9.0 * bell(z, cz - 5.0, 7.0) * bell(height, -6.0, 9.0)
        shade -= 8.0 * bell(height, -17.0, 5.0)
        tone -= (ear * shade)[:, None] * [1.01, 1.0, 0.95]
        return tone

    bake(a, skin, np.c_[island(skin), skin["NORMAL"], island(skin, 1)], mix)


def emboss(a, p):
    def combed(v, source, normal):
        x, y, z, mask, nx, ny, nz, tx, ty, tz, sign = v.T
        n = np.column_stack((nx, ny, nz))
        t = np.column_stack((tx, ty, tz))
        b = np.cross(n, t) * sign[:, None]
        _, arc, _, derivative, offset = locks(x, y, z)
        grad = np.column_stack((derivative, -np.sin(arc / 117.0), np.cos(arc / 117.0)))
        normal_xy = (
            np.column_stack(((t * grad).sum(1), (b * grad).sum(1))) * (offset * 62.0)[:, None]
        )
        normal_z = np.sqrt(np.maximum(0.0, 127.0**2 - (normal_xy * normal_xy).sum(1)))
        embossed = np.column_stack((normal_xy, normal_z)) + [128.0, 128.0, 128.0]
        return source + (mask * ease((y - 1613.0) / 49.0))[:, None] * (embossed - source)

    bake(a, p, np.c_[island(p, 1), p["NORMAL"], p["TANGENT"]], combed, True)


def skin_finish(a):
    """Blend jaw roughness across UV boundaries. Keep the other PBR channels."""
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
    _, face, weights = zbuffer(
        p["TEXCOORD_0"] * image.size, np.zeros(len(p["POSITION"])), tri, image.size[::-1]
    )
    # The original skin atlas uses the hair roughness on part of the jaw.
    # Work from the head island in 3D. Leave eyelids, eyebrows, lip gloss
    # and hair out of the repair, with a smooth transition into the ear.
    if a.role == "xu":
        selected = (face >= 0) & island(p, 1)[tri[face, 0]]
        pixels[selected, 1] = 244
        emboss(a, p)
    selected = (face >= 0) & island(p)[tri[face, 0]]
    v = p["POSITION"].astype(float) * 1000.0
    x, y, z = np.einsum("ij,ijk->ik", weights[selected], v[tri[face[selected]]]).T
    center = {"shen": -5.5, "lin": 3.0, "qiao": 0.0, "xu": -2.0}[a.role]
    r = abs(x - center)
    bound = band(y, 1418.0, 1596.0, 21.0) * band(z, -106.0, 9.0, 23.0) * ease((r - 25.0) / 15.0)
    bound *= 1.0 - ease((r - 57.0) / 13.0) * ease((z + 48.0) / 26.0)
    current = pixels[selected, 1].astype(float)
    base = 181.0 if a.role == "xu" else 147.0
    # Quantize only the repaired strip to keep the lossless map in budget.
    out = current + bound * (base - current)
    pixels[selected, 1] = np.where(bound > 0, base + 3.0 * np.round((out - base) / 3.0), current)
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
