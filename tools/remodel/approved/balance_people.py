"""Fit one diffuse colour field per mesh from four fixed views of a clothed actor.

Run on the *unbalanced* GLBs after relief.py. Requires the untouched reference PNG
directory and the corresponding capture_people.py renders. No camera-dependent
assets or capture adjustments. The fitted field lives in object space, is shared
across UV seams and is baked once into the existing diffuse maps.
"""

import argparse
from io import BytesIO
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import cv2
import numpy as np
from PIL import Image
from scipy import sparse

from glbio import Glb
from meshutil import adjacency, weld
from pixel_review import groups, references, rgb
from relief import pack

HERE = Path(__file__).resolve().parent
VIEWS = json.loads((HERE / "reference_views.json").read_text())


def project(points, view):
    x, y, z = points.T
    ox, oy = view["centre"]
    key = view["name"]
    if key == "side":
        u, depth = z - ox, x
    elif key == "back":
        u, depth = x - ox, -z
    else:
        u, depth = ox - x, z
    v = oy - y
    theta = np.radians(view.get("roll", 0.0))
    c, s = np.cos(theta), np.sin(theta)
    size = np.array(view["px"])
    screen = np.column_stack((c * u + s * v, c * v - s * u)) * (size[1] / view["size"])
    return screen + size * 0.5, depth


def observations(prims, role, plates, captures, zbuffer, lineup=None):
    """Estimate broad material response. Reject grazes, specular and torn edges."""
    xyz = np.vstack([p["POSITION"] for p in prims])
    offset = np.r_[0, np.cumsum([len(p["POSITION"]) for p in prims])]
    idx = np.vstack([p["indices"].astype(int) + k for p, k in zip(prims, offset)])
    signal = np.zeros((len(xyz), 4))
    views = VIEWS[role]
    if lineup is not None:
        views = [dict(name="lineup", centre=[0, 1.08], size=2.23, px=[340, 512])]
    for view in views:
        name = view["name"]
        target = np.asarray(plates[name], np.float32)
        render = np.asarray(
            rgb(lineup if lineup else captures / role / (name + ".png")), np.float32
        )
        if target.shape != render.shape or list(target.shape[1::-1]) != view["px"]:
            raise ValueError("Mismatched native resolution: " + role + "/" + name)
        xy, depth = project(xyz, view)
        _, hit, bary = zbuffer(xy, depth, idx, target.shape[:2])
        # Only for baking. Exclude background, border texels and silhouette
        # uncertainty from the illuminant estimate. Review still uses every pixel.
        inner = cv2.erode((hit >= 0).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
        tri = idx[hit[inner]]
        weight = bary[inner]
        ref = target[inner]
        src = render[inner]
        # Regularised log gain, suppress colour casts in deep shadows. A
        # large residual is usually a displaced edge, not an albedo signal.
        ratio = np.log((ref + 12.0) / (src + 12.0))
        grey = ratio.mean(1, keepdims=True)
        shade = grey + 0.65 * np.clip(ratio - grey, -0.16, 0.16)
        valid = np.clip(1.40 - np.abs(grey), 0.05, 1.0) * np.clip(
            src.mean(1, keepdims=True) / 28.0, 0.05, 1.0
        )
        valid *= np.clip((255.0 - src.max(1, keepdims=True)) / 32.0, 0.05, 1.0)
        measurements = (
            np.column_stack([shade.clip(-0.62, 0.62), np.ones(len(src))]) * valid
        )
        # Cap the statistical influence of the enlarged face detail on the
        # jacket. A close view still carries more samples per cm of skin.
        if name == "close":
            measurements *= 0.32
        for k in range(4):
            signal[:, k] += np.bincount(
                tri.ravel(),
                (weight * measurements[:, k, None]).ravel(),
                minlength=len(xyz),
            )
    return np.split(signal, offset[1:-1])


def smooth_field(p, signal):
    """Smooth along the surface, not across adjoining limbs in the atlas."""
    pos, faces, labels = weld(p["POSITION"], p["indices"].astype(int))
    sums = np.zeros((len(pos), 4))
    np.add.at(sums, labels, signal)
    # Limit confidence of a single large triangle at the lip of an occluder.
    sums /= np.maximum(1.0, sums[:, 3:] * 0.085)
    a = adjacency(faces, len(pos)).astype(float)
    inv = sparse.diags(1.0 / np.maximum(1.0, np.asarray(a.sum(axis=1)).ravel()))
    kernel = inv @ a
    field = sums.copy()
    for _ in range(12):
        field = 0.14 * sums + 0.86 * (kernel @ field)
    gain = np.exp(0.94 * field[:, :3] / (0.39 + field[:, 3:]))
    return np.clip(gain, 0.69, 1.45)[labels]


def soften_neck(color, face, bary, tri, parts, portrait):
    """Reproject the visible knit-side skin into the hidden side of the neck.

    The front plait covered part of the throat in the reference. The first
    bake filled that gap with dark hair. Reconstruct it from the central
    skin strip and retain the edges of the jaw and the original camera UVs.
    """
    pos = np.vstack([p["POSITION"] for p, _ in parts])
    x, y, z = pos.T
    neck = (y < 1.496) & (y > 1.38) & (z < 0.006)
    where = (face >= 0) & neck[tri].any(1)[face]
    xyz = np.einsum("ni,nij->nj", bary[where], pos[tri[face[where]]])
    x, y, z = xyz.T

    def ease(v):
        v = np.clip(v, 0.0, 1.0)
        return v * v * (3 - 2 * v)

    neck = (
        ease((1.485 - y) / 0.028)
        * ease((z + 0.115) / 0.025)
        * ease((0.012 - z) / 0.056)
    )
    xy, _ = project(xyz, VIEWS["class_girl"][-1])
    # Wrap the strip around the sides instead of stretching the outer
    # pixels into the back. Sample a little lower than the shadow of the chin.
    xy[:, 0] = 209 + 66 * np.tanh((xy[:, 0] - 209) / 80)
    xy[:, 1] = np.clip(xy[:, 1] + 12, 393, 483)
    sample = np.asarray(portrait, np.float32)
    local = np.vstack(
        [
            cv2.remap(
                sample, chunk[:, None, :].astype(np.float32), None, cv2.INTER_LINEAR
            )
            for chunk in np.array_split(xy, 1 + len(xy) // 16384)
        ]
    ).reshape(-1, 3)
    color[where] += (0.88 * neck[:, None]) * (local - color[where])


def write_atlas(g, source, parts, zbuffer, neck=None):
    original = Image.open(BytesIO(g.image_bytes(source)))
    width, height = original.size
    # Only the gain is interpolated. Original colour detail and resolution
    # remain on their own atlas. Pull the nearest field into the mip gutters.
    uv = np.vstack([p["TEXCOORD_0"] for p, _ in parts]) * [width, height]
    offset = np.r_[0, np.cumsum([len(p["POSITION"]) for p, _ in parts])]
    tri = np.vstack([p["indices"].astype(int) + k for (p, _), k in zip(parts, offset)])
    delta = np.vstack([v for _, v in parts]).astype(np.float32)
    _, face, bary = zbuffer(uv, np.zeros(len(uv)), tri, (height, width))
    good = face >= 0
    gain = np.ones((height, width, 3), np.float32)
    for i in range(3):
        residual = delta[tri[:, i]] - 1.0
        gain[good] += bary[good, i, None] * residual[face[good]]
    dist, label = cv2.distanceTransformWithLabels(
        (~good).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL
    )
    edge = (~good) & (dist < 8.0)
    gain[edge] = gain[good][label[edge] - 1]
    color = np.asarray(original.convert("RGB"), np.float32)
    if neck is not None:
        soften_neck(color, face, bary, tri, parts, neck)
    adjusted = Image.fromarray(np.clip(np.rint(color * gain), 0, 255).astype(np.uint8))
    data = BytesIO()
    if original.format == "JPEG":
        # Keep the source quantisation tables and chroma resolution.
        adjusted.format = "JPEG"
        adjusted.quantization = original.quantization
        adjusted.layer = original.layer
        adjusted.save(data, "JPEG", quality="keep", optimize=True)
    else:
        adjusted.save(data, "PNG")
    return data.getvalue()


def preserve_specular(doc):
    """Carry the Khronos dielectric factor across both Godot import paths."""
    for material in doc["materials"]:
        ext = material.get("extensions", {}).get("KHR_materials_specular", {})
        if "specularFactor" in ext:
            material.setdefault("extras", {})["wdfz_specular_factor"] = ext[
                "specularFactor"
            ]


def balance(model, target, plates, captures, zbuffer, feedback, lineup):
    g = Glb(model)
    prims = [p for p in g.primitives() if p["material"] != "R06_ReadingBook"]
    mats = {m["name"]: m for m in g.doc["materials"]}
    maps = {}
    fields = observations(prims, model.stem, plates, captures, zbuffer)
    residuals = [
        observations(prims, model.stem, plates, stage, zbuffer) for stage in feedback
    ]
    # X09 uses the R05 uniform in a brighter lineup. Both rows inform a
    # single material. Keep the expression, skin and hair specific to R05.
    suit = None
    if lineup is not None and model.stem == "class_boy":
        suit = observations(prims, model.stem, plates, captures, zbuffer, lineup)
    for i, (p, obs) in enumerate(zip(prims, fields, strict=True)):
        mat = p["material"]
        if mat not in ("Skin", "high-poly", "teeth_base") and "casualsuit" not in mat:
            continue
        tex = mats[mat]["pbrMetallicRoughness"]["baseColorTexture"]["index"]
        source = g.doc["textures"][tex]["source"]
        gain = smooth_field(p, obs)
        # Each successive observation comes from a real import of the last
        # pass. Multiply gains on the original texels and encode only once.
        for j, step in enumerate(residuals):
            gain *= smooth_field(p, step[i]) ** (0.77 * 0.78**j)
        if suit is not None and "casualsuit" in mat:
            gain *= smooth_field(p, suit[i]) ** 0.36
        maps.setdefault(source, []).append((p, gain.clip(0.56, 1.68)))
    changes = {}
    for src, parts in maps.items():
        is_neck = model.stem == "class_girl" and parts[0][0]["material"] == "Skin"
        neck = plates["close"] if is_neck else None
        changes[g.doc["images"][src]["bufferView"]] = write_atlas(
            g, src, parts, zbuffer, neck
        )
    preserve_specular(g.doc)
    pack(g, target, changes)
    out = Glb(target)
    for p, q in zip(Glb(model).primitives(), out.primitives(), strict=True):
        assert all(np.array_equal(x, q[k]) for k, x in p.items())
    print(
        model.stem,
        len(changes),
        "maps",
        model.stat().st_size,
        "->",
        target.stat().st_size,
        flush=True,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("originals", "source", "captures", "output"):
        parser.add_argument(key, type=Path)
    parser.add_argument("roles", nargs="*", default=list(VIEWS))
    parser.add_argument(
        "--feedback",
        type=Path,
        action="append",
        default=[],
        help="Raw four-view renders of each prior calibrated stage, in order.",
    )
    parser.add_argument(
        "--lineup",
        type=Path,
        help="Additional prior X09 class_boy-base.png render for the shared tracksuit.",
    )
    args = parser.parse_args()
    if args.output.resolve() == args.source.resolve():
        parser.error("Supply a separate output directory")
    files = references(args.originals)
    cv2.setNumThreads(1)
    with TemporaryDirectory() as work:
        lib = Path(work) / "raster.so"
        subprocess.run(
            [
                os.getenv("CC", "cc"),
                "-O3",
                "-fPIC",
                "-shared",
                str(HERE / "boy/r05_fit.c"),
                "-o",
                str(lib),
                "-lm",
            ],
            check=True,
        )
        os.environ["APPROVED_RASTER_LIB"] = str(lib)
        from boy.raster import zbuffer

        for role in args.roles:
            plates = {
                Path(shot).stem: rgb(files[name]).crop(rect)
                for name, _, rect, shot in groups()
                if shot.startswith(f"R/{role}/")
            }
            if role == "class_boy" and args.lineup:
                original = rgb(files["X09"])
                plates["lineup"] = np.mean(
                    [
                        np.asarray(original.crop((230, y, 570, y + 512)))
                        for y in (0, 512)
                    ],
                    axis=0,
                )
            balance(
                args.source / (role + ".glb"),
                args.output / (role + ".glb"),
                plates,
                args.captures,
                zbuffer,
                args.feedback,
                args.lineup,
            )


if __name__ == "__main__":
    main()
