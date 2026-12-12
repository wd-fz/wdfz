"""R06 frame, lenses and articulated temples in the landmark camera's coordinates."""

import numpy as np
import cv2
from scipy.interpolate import CubicSpline

# Screen-left rim traced in close.png, relative to the portrait crop.
RIM = [
    (162, 273),
    (164, 265),
    (169, 260),
    (180, 257),
    (201, 255.5),
    (225, 256),
    (241, 259),
    (250, 263),
    (254, 271),
    (253, 284),
    (247, 301),
    (240, 309),
    (231, 312),
    (213, 313),
    (192, 312.5),
    (176, 310),
    (169, 307),
    (166, 301),
    (163, 286),
]
CENTER = 269.7
SKIN_ATLAS_ROUGHNESS = {"hair": 0.94}


def rims():
    ring = np.array(RIM + [RIM[0]])
    t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(ring, axis=0), axis=1))]
    a = CubicSpline(t, ring, bc_type="periodic")(np.linspace(0, t[-1], 84, endpoint=False))
    yield a
    yield a * [-1, 1] + [2 * CENTER, -1]


def clean(name, img):
    """Erase only the wire frame and pads. The eyes remain in the texture."""
    mask = np.zeros(img.shape[:2], np.uint8)
    if name in ("close", "front"):

        def line(points, width, closed=False):
            points = np.array(points)
            if name == "front":
                points = (points - [CENTER, 274]) * 0.29 + [192, 88]
                width = max(2, round(width * 0.29))
            cv2.polylines(mask, [np.rint(points).astype(np.int32)], closed, 255, width)

        for outline in rims():
            line(outline, 4, True)
        line([(253, 271), (268, 269), (286, 270)], 5)
        for a, b in ((251, 247), (288, 292)):
            line([(a, 281), (b, 292)], 6)
        line([(162, 272), (144, 274), (127, 280)], 9)
        line([(376, 271), (391, 271), (407, 279)], 9)
    elif name == "side":
        cv2.polylines(mask, [np.array([(84, 83), (94, 85), (141, 87)])], False, 255, 4)
        cv2.polylines(mask, [np.array([(84, 82), (86, 98), (90, 98), (93, 88)])], False, 255, 2)
    else:
        return img
    ref = np.rint(img * 255).astype("uint8")
    return cv2.inpaint(ref, mask, 4, cv2.INPAINT_NS).astype(np.float32) / 255


def build(parts, jk, neck, Pc, Tc, tree):
    # The suit already has a modelled shirt collar. Add a fine combed outer layer
    # after the bake so that it cannot leave shadows on the underlayer.
    from refine import shape

    shape(parts, neck)


def glasses(parts, add_prim, first):
    import trimesh
    from acc_r02 import _close_to_metric, _cast, _orient, _tube
    from bake import Close
    from meshutil import vertex_normals
    from refviews import load_views

    c = Close(load_views()["front"])
    head = trimesh.Trimesh(parts["head"]["V"], parts["head"]["T"], process=False)
    centers = [_close_to_metric(c, rim) for rim in rims()]
    xy = np.vstack(centers)
    face, _ = _cast(head, np.c_[xy, np.full(len(xy), -1)], np.tile([0, 0, 1.0], (len(xy), 1)))
    z0 = np.nanmin(face[:, 2] - xy[:, 0] ** 2 * 2) - 0.004
    V, F, lenses, lens_faces = [], [], [], []
    spines = []

    def wire(path, width, height, normal):
        v, f = _tube(path, width, height, np.array(normal))
        F.extend(_orient(v, f, path) + len(V))
        V.extend(v)

    for rim in centers:
        z = z0 + rim[:, 0] ** 2 * 2
        ring = np.c_[rim, z]
        # Slightly bowed, nearly invisible anti-reflection lenses.
        center = ring.mean(0)
        center[2] -= 0.001
        offset = len(lenses)
        lenses.append(center)
        lenses.extend(ring)
        for i in range(len(ring)):
            lens_faces.append([offset, offset + i + 1, offset + 1 + (i + 1) % len(ring)])
        wire(np.vstack([ring, ring[:1]]), 0.00104, 0.00175, [0.0, 0.0, -1.0])
        s = np.sign(center[0])
        high = ring[ring[:, 1] > center[1] + 0.005]
        bridge = high[np.argmin(np.abs(high[:, 0]))]
        spines.append(bridge)
        hinge = high[np.argmax(np.abs(high[:, 0]))]
        # Trace the front hinge to the auricular root shown on the side panel.
        steps = np.linspace(0, 1, 35)
        zz = hinge[2] + (0.002 - hinge[2]) * steps**1.55
        dx = zz - hinge[2]
        yy = hinge[1] - 0.003 * steps - 0.014 * np.clip((steps - 0.82) / 0.18, 0, 1) ** 2
        yy += 0.0007 * np.sin(steps * 4)
        loc, _ = _cast(head, np.c_[np.full(len(zz), 0.30 * s), yy, zz], np.tile([-s, 0, 0], (len(zz), 1)))
        x = np.interp(
            dx, [0, 0.003, 0.012, 0.068, 0.10, 0.13], [abs(hinge[0]), 0.066, 0.071, 0.074, 0.076, 0.073]
        )
        x = np.maximum(x, np.minimum(0.077, np.nan_to_num(abs(loc[:, 0])) + 0.0020))
        path = np.c_[s * x, yy, zz]
        path[0] = hinge
        wire(path, 0.0019, 0.0033, [0.0, 1.0, 0.0])
        wire(path[2:5], 0.0024, 0.0038, [0.0, 1.0, 0.0])
        inner = ring[np.argmin(abs(ring[:, 0]) + abs(ring[:, 1] - center[1]))]
        loc, _ = _cast(head, inner[None, :], np.array([[0.0, 0.0, 1.0]]))
        if np.isfinite(loc).all():
            stop = loc[0] + [0.0, 0.0, -0.0008]
            wire(np.linspace(inner, stop, 4), 0.0015, 0.0012, [0.0, 1.0, 0.0])
            wire(np.vstack((stop + [0, -0.0024, 0], stop + [0, 0.0024, 0])), 0.0025, 0.0014, [0.0, 0.0, 1.0])
    bridge = np.linspace(*spines, 12)
    bridge[:, 1] += 0.0015 * np.sin(np.linspace(0, np.pi, len(bridge)))
    nose, _ = _cast(
        head, np.c_[bridge[:, :2], np.full(len(bridge), -1)], np.tile([0.0, 0.0, 1.0], (len(bridge), 1))
    )
    bridge[:, 2] = np.minimum(bridge[:, 2], nose[:, 2] - 0.003)
    wire(bridge, 0.00148, 0.0022, [0.0, 0.0, -1.0])
    for mat, vertices, faces in [(first, V, F), (first + 1, lenses, lens_faces)]:
        vertices = np.asarray(vertices)
        faces = np.asarray(faces)
        w = np.tile(parts["eyes"]["W"][0], (len(vertices), 1))
        if mat == first + 1:
            n = np.cross(
                vertices[faces[:, 1]] - vertices[faces[:, 0]], vertices[faces[:, 2]] - vertices[faces[:, 0]]
            )
            faces[n[:, 2] > 0] = faces[n[:, 2] > 0, ::-1]
        add_prim(vertices, vertex_normals(vertices, faces), np.zeros((len(vertices), 2)), faces, w, mat)


def prims(parts, add_prim, first, orient_outward):
    glasses(parts, add_prim, first)
    from fringe import comb

    comb(parts, add_prim, first + 3)
    import reader

    reader.geometry(parts, add_prim, first + 2)


def images(add_image, work):
    import reader

    from fringe import palette

    return {"book": reader.texture(work, add_image), "hair": palette(work, add_image)}


def materials(tex):
    return [
        {
            "name": "R06_Gunmetal",
            "pbrMetallicRoughness": {
                "baseColorFactor": [0.039, 0.045, 0.052, 1.0],
                "metallicFactor": 0.58,
                "roughnessFactor": 0.43,
            },
        },
        {
            "name": "ClearPrescriptionGlass",
            "alphaMode": "BLEND",
            "doubleSided": True,
            "pbrMetallicRoughness": {
                "baseColorFactor": [0.75, 0.84, 0.88, 0.012],
                "metallicFactor": 0.0,
                "roughnessFactor": 0.21,
            },
            "extensions": {"KHR_materials_specular": {"specularFactor": 0.01}},
        },
        {
            "name": "R06_ReadingBook",
            "pbrMetallicRoughness": {
                "baseColorTexture": {"index": tex["book"]},
                "metallicFactor": 0.0,
                "roughnessFactor": 0.86,
            },
        },
        {
            "name": "R06_CombedHair",
            "extensions": {"KHR_materials_specular": {"specularFactor": 0.08}},
            "doubleSided": True,
            "pbrMetallicRoughness": {
                "baseColorTexture": {"index": tex["hair"]},
                "metallicFactor": 0.0,
                "roughnessFactor": 0.91,
            },
        },
    ]


def meshes(prims):
    return [
        {"name": "CampusTeacher", "primitives": prims[:-1]},
        {"name": "ReadingBook", "primitives": prims[-1:]},
    ]


def detail(parts, work, acc_tex, add_image):
    """I04 trouser twill and I07 leather relief only on those UV islands."""
    from raster import silhouette
    from surfaces.inject import inject

    for keys, material in [(("trousers",), "I04"), (("shoeL", "shoeR", "soleL", "soleR"), "I07")]:
        mask = np.zeros((1024, 1024), bool)
        for name in keys:
            p = parts[name]
            uv = p["uv"] * [1024, -1024] + [0, 1024]
            mask |= silhouette(uv, p["Tuv"], mask.shape, sub=1) > 0
        inject(work + "tex_cloth_normal.png", mask, material)
