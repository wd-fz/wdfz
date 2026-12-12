"""R01–03. Fair the profile and comb tapered, skinned locks along the actual scalp.

Run once on the relieved characters, after the R02 collar and before diffuse
calibration. Coordinates are in bind space. No camera vectors at runtime.
"""

import argparse
import os
from io import BytesIO
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image
from scipy import ndimage
from scipy.sparse.csgraph import connected_components

from glbio import Glb
from meshutil import adjacency, vertex_normals, weld
from relief import pack

# Crown centres, parting and the left/right extent of the fringe in radians.
HEADS = {
    "lin": ((-0.004, 1.617, -0.033), -0.38, 1.49),
    "shen": ((-0.004, 1.610, -0.030), 0.06, 1.50),
    "qiao": ((0.001, 1.604, -0.016), -0.02, 1.48),
}


def unit(x):
    return x / np.maximum(np.linalg.norm(x, axis=-1, keepdims=True), 1e-9)


def rise(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def profile(skin, role):
    """Smooth the missing side of the cheek, keeping lip and lid rims fixed."""
    p, faces, order = weld(skin["POSITION"].astype(float), skin["indices"].astype(int))
    a = adjacency(faces, len(p)).astype(float)
    _, labels = connected_components(a)
    head = labels == np.argmax(np.bincount(labels))
    x0, y0, z0 = HEADS[role][0]
    x, y, z = p.T
    r = np.abs(x - x0)
    # Preserve the tragus and the concha. Round the ridge just below the lobe.
    ear = (
        rise((r - 0.058) / 0.013)
        * rise((y - 1.53) / 0.025)
        * rise((z - z0 + 0.052) / 0.020)
    )
    side = rise((r - 0.034) / 0.028) * rise((z - z0 + 0.096) / 0.045)
    influence = head * side * rise((y - 1.418) / 0.065) * rise((1.655 - y) / 0.064)
    if role == "qiao":
        # In the side view the upper helix is under the tied-back hair.
        p[:, 0] -= np.sign(x - x0) * np.maximum(r - 0.071, 0) * 0.56 * ear * influence
    gain = (0.36 * influence * (1 - 0.86 * ear))[:, None]
    den = np.maximum(np.asarray(a.sum(1)), 1.0)
    for _ in range(9):
        p += gain * ((a @ p) / den - p)
    n = vertex_normals(p, faces)
    normals = skin["NORMAL"].copy()
    mask = influence[order] > 0
    normals[mask] = n[order[mask]]
    return p[order], normals


def radial_surface(pos, tri, center, raster):
    """Unwrap only the upper hemisphere for ray intersections through hair."""
    u = pos - center
    dist = np.linalg.norm(u, axis=1)
    phi = np.arctan2(u[:, 0], -u[:, 2])
    lat = np.arcsin((u[:, 1] / np.maximum(dist, 0.0001)).clip(-1, 1))
    selected = tri[(u[tri, 1].max(1) > -0.058) & (np.ptp(phi[tri], axis=1) < np.pi)]
    uv = np.column_stack([(phi + np.pi) * 180.0, (lat + 0.75) * 180.0])
    depth, _, _ = raster(uv, -dist, selected, (421, 1132))
    good = np.isfinite(depth)
    fill = ndimage.distance_transform_edt(
        ~good, return_distances=False, return_indices=True
    )
    radius = ndimage.gaussian_filter(-depth[tuple(fill)], 2.1)

    def surface(az, el):
        grid = np.stack([(el + 0.75) * 180.0 - 0.5, (az + np.pi) * 180.0 - 0.5])
        length = ndimage.map_coordinates(radius, grid, order=1, mode="nearest")
        n = np.stack(
            [np.cos(el) * np.sin(az), np.sin(el), -np.cos(el) * np.cos(az)], axis=-1
        )
        return center + length[..., None] * n, n

    return surface


def locks(role, skin, points, raster, crown=False):
    rng = np.random.default_rng(501 + list(HEADS).index(role))
    center, part, arc = HEADS[role]
    surface = radial_surface(points, skin["indices"], np.array(center), raster)
    verts, normals, faces, uvs = [], [], [], []
    count = 13
    t = np.linspace(0.0, 1.0, count)

    def sweep(az, el, width, lift):
        pos, n = surface(az, el)
        tangent = unit(np.gradient(pos, axis=0))
        side = unit(np.cross(tangent, n))
        # Bury the root, lift the shaft and taper to a point near the hairline.
        h = lift * np.sin(np.pi * t) ** 0.8 - 0.004 * (1 - t) ** 5 - 0.0004 * t**7
        w = width * (0.63 + 0.54 * np.sin(t**0.72 * np.pi) ** 0.58) * (1 - 0.11 * t**3)
        axis = pos + h[:, None] * n
        p = (
            axis[:, None, :]
            + (side * w[:, None])[:, None, :] * np.array([-1.0, 0, 1])[None, :, None]
        )
        p[:, 1] += n * (0.36 * w[:, None])
        normal = unit(0.77 * n + 0.23 * unit(np.cross(side, tangent)))
        nn = unit(
            normal[:, None, :]
            + side[:, None, :] * np.array([-0.19, 0, 0.19])[None, :, None]
        )
        tint = np.clip(rng.normal(0.48, 0.16), 0.035, 0.90)
        uv = np.stack(
            [
                np.broadcast_to([tint - 0.02, tint + 0.06, tint], (count, 3)),
                np.tile(t[:, None], (1, 3)),
            ],
            axis=2,
        )
        k = np.arange(count * 3).reshape(count, 3)[:-1, :2].ravel()
        triangles = np.vstack(
            [np.column_stack([k, k + 1, k + 3]), np.column_stack([k + 3, k + 1, k + 4])]
        )
        a, b, c = p.reshape(-1, 3)[triangles].transpose(1, 0, 2)
        flip = (np.cross(b - a, c - a) * nn.reshape(-1, 3)[triangles[:, 0]]).sum(1) < 0
        triangles[flip] = triangles[flip, ::-1]
        faces.append(triangles + len(verts) * count * 3)
        verts.append(p.reshape(-1, 3))
        normals.append(nn.reshape(-1, 3))
        uvs.append(uv.reshape(-1, 2))

    for sign in [-1, 1]:
        # Each short lock shares its guide with two to four stray hairs.
        for i in range(24):
            f = (i + rng.random()) / 24.0
            bend = rng.uniform(-0.16, 0.14)
            length = rng.uniform(-0.072, 0.064)
            for _ in range(3):
                r = f + rng.uniform(-0.024, 0.024)
                phase = rng.uniform(-2.1, 2.1)
                curl = bend * np.sin(np.pi * t) + 0.032 * np.sin(t * 8.5 + phase)
                if role == "qiao":
                    # Centre part sweeps away from the brow towards the tie.
                    az = part + sign * (
                        0.14 + 0.27 * (1 - r) + t * (2.07 + 0.23 * r) + curl
                    )
                    el = 0.83 + 0.62 * r - t**1.43 * (0.89 + 0.35 * r) + length
                else:
                    # R01 sweeps across the brow. R02 has a shorter fringe.
                    roots = part * (1 - r) + sign * (0.12 + 1.04 * r)
                    tip = part * (1 - r) + sign * r * arc
                    az = (
                        roots * (1 - t)
                        + tip * t
                        + curl
                        + (0.54 * (1 - r) * t**0.85 if role == "lin" else -0.06 * t)
                    )
                    tip_lat = (
                        0.21 - 0.40 * r**3 if role == "lin" else 0.202 - 0.265 * r**3
                    )
                    el = (
                        1.16
                        - 0.45 * r
                        + t
                        * (tip_lat - 1.16 + 0.45 * r + length + rng.normal(0, 0.046))
                    )
                sweep(
                    az, el, rng.uniform(0.00039, 0.00126), rng.uniform(0.00073, 0.00205)
                )
        for _ in range(19):
            r = rng.uniform(0, 1)
            # Break the hard contour of the crown on both sides.
            az = sign * (0.33 + 1.98 * r + 0.49 * t)
            el = 1.54 - t * (0.84 + 0.56 * r) + 0.023 * np.sin(t * 12 + r * 5)
            sweep(az, el, rng.uniform(0.00028, 0.00057), rng.uniform(0.00035, 0.00135))
    if role == "qiao":
        # Fine, irregular sideburns below the high ponytail. Keep the inner
        # edge off the eyes, with shorter loose locks near the ears.
        for sign in (-1, 1):
            for i in range(14):
                f = (i + rng.random()) / 14
                az = sign * (0.68 + 0.62 * f + 0.115 * np.sin(t * 4.7 + f * 1.7))
                el = 0.62 - t * rng.uniform(0.83, 1.20)
                sweep(
                    az, el, rng.uniform(0.00038, 0.00073), rng.uniform(0.0016, 0.0027)
                )
    if crown:
        # A second whorl breaks the continuous highlight on the cap. These
        # roots start behind the part and follow the scalp into the fringe.
        for sign in (-1,1):
            for i in range(50):
                r = (i+rng.random())/50
                spread = .28 if role=='qiao' else .16
                az = part + sign*(.13+1.5*r+spread*t+.13*np.sin(4*t+i))
                el = 1.51-r*.28-t*(.54+.32*r)+rng.uniform(-.09,.04)
                sweep(az,el,rng.uniform(.0007,.0020),rng.uniform(.003,.006))
    v = np.vstack(verts)
    top = points[:, 1].max()
    v[:, 1] -= max(0, v[:, 1].max() - top) * rise((v[:, 1] - top + 0.025) / 0.024)
    return v, np.vstack(normals), np.vstack(uvs), np.vstack(faces)


def groom(source, dest, raster):
    role = source.stem
    g = Glb(source)
    d = g.doc
    mesh = d["meshes"][0]
    assert all(m["name"] != "CombedLocks" for m in d["materials"])
    skin, eye = g.primitives()[:2]
    assert skin["material"] == "Skin" and eye["material"] == "high-poly"
    position, normal = profile(skin, role)
    changes = {}
    for key, data in [("POSITION", position), ("NORMAL", normal)]:
        a = d["accessors"][mesh["primitives"][0]["attributes"][key]]
        view = a["bufferView"]
        changes[view] = np.asarray(data, "<f4").tobytes()
        assert len(changes[view]) == d["bufferViews"][view]["byteLength"]
        if key == "POSITION":
            a.update(min=data.min(0).tolist(), max=data.max(0).tolist())

    def view(data):
        key = len(d["bufferViews"])
        d["bufferViews"].append(dict(buffer=0, byteLength=len(data)))
        changes[key] = data
        return key

    def append(array, kind, integer=False):
        arr = np.ascontiguousarray(array, "<u2" if integer else "<f4")
        a = dict(
            bufferView=view(arr.tobytes()),
            count=len(arr),
            componentType=5123 if integer else 5126,
            type=kind,
        )
        if kind == "VEC3":
            a.update(min=arr.min(0).tolist(), max=arr.max(0).tolist())
        d["accessors"].append(a)
        return len(d["accessors"]) - 1

    v, n, uv, t = locks(role, skin, position, raster)
    attrs = dict(
        POSITION=append(v, "VEC3"),
        NORMAL=append(n, "VEC3"),
        TEXCOORD_0=append(uv, "VEC2"),
    )
    for key in ("JOINTS_0", "WEIGHTS_0"):
        attrs[key] = append(
            np.tile(eye[key][0], (len(v), 1)), "VEC4", key == "JOINTS_0"
        )
    # A small hair-colour ramp, shared by every tuft on this actor.
    tint = {
        "lin": [1.0, 0.92, 0.89],
        "shen": [0.94, 0.95, 1.0],
        "qiao": [0.95, 0.96, 1.0],
    }[role]
    color = np.linspace(8, 43 if role == "shen" else 58, 128)[None, :, None] * np.array(
        tint
    )
    # Feather the last 30% in the material. Subpixel opaque geometry
    # otherwise breaks into a line of dots on the temples at 1x MSAA.
    h = np.linspace(0.0, 1.0, 64)
    alpha = 182.0 * rise(h / 0.19) * rise((1 - h) / 0.37)
    rgba = np.concatenate(
        [
            np.repeat(color, 64, axis=0),
            np.broadcast_to(alpha[:, None, None], (64, 128, 1)),
        ],
        axis=2,
    )
    data = BytesIO()
    Image.fromarray(np.rint(rgba).astype("uint8")).save(data, "PNG")
    d["images"].append(
        dict(mimeType="image/png", name="Fibre", bufferView=view(data.getvalue()))
    )
    d["textures"].append(dict(source=len(d["images"]) - 1))
    mat = dict(
        name="CombedLocks",
        doubleSided=True,
        alphaMode="BLEND",
        pbrMetallicRoughness=dict(
            baseColorTexture=dict(index=len(d["textures"]) - 1),
            metallicFactor=0.0,
            roughnessFactor=0.88,
        ),
        extensions={"KHR_materials_specular": {"specularFactor": 0.19}},
    )
    d["materials"].append(mat)
    mesh["primitives"].append(
        dict(
            attributes=attrs,
            indices=append(t.ravel(), "SCALAR", True),
            material=len(d["materials"]) - 1,
        )
    )
    pack(g, dest, changes)
    print(role, len(v), len(t), dest.stat().st_size, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.source.resolve() == args.output.resolve():
        parser.error("Use a separate directory for the groomed actors")
    with TemporaryDirectory() as work:
        lib = Path(work) / "raster.so"
        subprocess.run(
            [
                os.getenv("CC", "cc"),
                "-O3",
                "-fPIC",
                "-shared",
                str(Path(__file__).parent / "boy/r05_fit.c"),
                "-o",
                str(lib),
                "-lm",
            ],
            check=True,
        )
        os.environ["APPROVED_RASTER_LIB"] = str(lib)
        from boy.raster import zbuffer

        for name in HEADS:
            groom(args.source / (name + ".glb"), args.output / (name + ".glb"), zbuffer)
