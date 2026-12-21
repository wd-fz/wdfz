"""Rebuild the shared R05 classroom seats from the completed moving actors."""

import argparse
import tempfile
from io import BytesIO
from pathlib import Path

import numpy as np
from check_rotations import widths
from finish_mesh import Finish
from PIL import Image
from pupils.row_reduce import OFFSET, furniture, solve
from rotation_fit import budget_save
from sculpt_cast import CAST, checked, prepare_raster

ORIGINAL = "693c9eee029f9cde952ea36d296d1f5647edafa8afb42e6bfea3f90cccbfd8dd"
SOURCES = {
    "class_boy": "f0c5a6cb3bea40efac5ab3bb18797ca8c7d7f174788b38d95a5b052fb617ce59",
    "class_girl": "6b8d49db8464a2119c67b24d17f17bb0da7cffdd92e9eabdfec63ce5f677c77f",
}
# Skin occupies one half of the atlas. Keep four-pixel gutters on every chart.
CELLS = (
    [(0, 0, 1024), (1024, 0, 824)]
    + [(1024 + i * 192, 824, 192) for i in range(4)]
    + [(1848, i * 192, 192) for i in range(5)]
)


def atlas_tile(actor, image, mat, cell, paint):
    x, y, width = cell
    size = width - 8
    im = Image.open(BytesIO(actor.g.image_bytes(image))).convert("RGB")
    if mat == "R05_Flyaways":
        # Fade the thin exposed ends into a lighter shade on the opaque material.
        w = np.linspace(0, 1, im.height)[:, None, None]
        pigment = np.asarray(im, dtype=float) + [8.0, 8.0, 9.0] + w**1.4 * 40.0
        im = Image.fromarray(pigment.clip(0, 255).astype(np.uint8))
    tile = im.resize((size, size), Image.Resampling.LANCZOS)
    paint.paste(Image.fromarray(np.pad(np.asarray(tile), ((4, 4), (4, 4), (0, 0)), "edge")), (x, y))
    return x + 4, y + 4, size


def pack(row, part, actor, pieces, *, atlas_limit=None, recode=None):
    paint = Image.new("RGB", (2048, 1024), "white")
    xyz, normals, t, uv, colors = [], [], [], [], []
    slots = {}
    # The boy uses five stock images. His shirt fills the vacant bottom
    # square and his lapel fills the tall strip on the right.
    custom = {"polo": (1604, 828), "lapel": (1852, 4)}
    if (
        any(piece.tile is not None for piece in pieces.values())
        and len({actor.source(p) for p in actor.parts}) > 5
    ):
        raise ValueError("No free shirt tiles")
    index = 0
    for p in actor.parts:
        mat = p["material"]
        image = actor.source(p)
        if image not in slots:
            slots[image] = atlas_tile(actor, image, mat, CELLS[len(slots)], paint)
        x, y, size = slots[image]
        color = actor.mats[mat]["pbrMetallicRoughness"].get("baseColorFactor", [1.0, 1.0, 1.0, 1.0])
        for name, a in pieces.items():
            if a.mat != mat:
                continue
            xyz.append((a.v + OFFSET) * 0.001)
            normals.append(a.normals)
            t.append(a.t + index)
            index += len(a.v)
            if a.tile is not None:
                pos = custom[name]
                paint.paste(a.tile, pos)
                uv.append((pos + a.uv * a.tile.size) / [2048.0, 1024.0])
            else:
                uv.append(([x, y] + size * a.uv.clip(0, 1)) / [2048.0, 1024.0])
            rgba = np.broadcast_to(color, (len(a.v), 4)).copy()
            if a.shade is not None:
                rgba[:, :3] *= a.shade[:, None]
            colors.append(rgba)
    if index > len(part["POSITION"]) or sum(map(len, t)) > len(part["indices"]):
        raise ValueError(f"{actor.role} exceeds original seat budget")
    original = widths([part])
    part["POSITION"] = np.vstack(xyz).astype("f")
    part["NORMAL"] = np.vstack(normals).astype("f")
    part["indices"] = np.vstack(t).astype(int)
    part["TEXCOORD_0"] = np.vstack(uv).astype("f")
    part["COLOR_0"] = np.vstack(colors).astype("f")
    if min(widths([part]) / original) < 0.95:
        raise ValueError(f"{actor.role} collapsed in profile")
    image = row.source(part)
    byte_limit = len(row.g.image_bytes(image))
    if atlas_limit is not None:
        byte_limit = min(byte_limit, atlas_limit)
    for quality in range(93, 85, -1):
        buf = BytesIO()
        paint.save(buf, format="JPEG", quality=quality, subsampling=0, optimize=True)
        if buf.tell() <= byte_limit:
            break
    else:
        if recode is None:
            raise ValueError(f"{actor.role} exceeded JPEG budget")
        buf = BytesIO(recode(buf.getvalue(), byte_limit))
        if len(buf.getbuffer()) > byte_limit:
            raise ValueError(f"{actor.role} exceeded JPEG budget")
    row.changes[row.doc["images"][image]["bufferView"]] = buf.getvalue()
    print(
        part["material"],
        index,
        "vertices",
        len(part["indices"]),
        "triangles",
        len(buf.getbuffer()),
        "atlas bytes",
    )


def build(source, target, work):
    # The assembly, glTF slots and budgets come from the original static model.
    # Geometry and paint are taken from the verified moving actors.
    row = checked(source, ORIGINAL)
    props = furniture(Finish(target / "assets/campus/architecture/furnishings.glb"))
    for part, (name, digest) in zip(row.parts, SOURCES.items(), strict=True):
        actor = checked(target / CAST / (name + ".glb"), digest)
        pack(row, part, actor, solve(actor, props, work))
    path = work / "classmates.glb"
    budget_save(row, path)
    if path.stat().st_size > source.stat().st_size:
        raise ValueError("R05 classroom file grew")
    return path


def verify(source, result, work):
    # Unlike a bind-space edit, the compact seat has new topology. Rebuild
    # all streams and both atlases, including UV splits, then compare bytewise.
    expected = build(source, result.parents[3], work)
    if expected.read_bytes() != result.read_bytes():
        raise ValueError("R05 shared classroom mesh differs from the replay")
    parts = Finish(result).parts
    return (
        len(parts),
        sum(len(p["indices"]) for p in parts),
        source.stat().st_size,
        result.stat().st_size,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("target", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if args.source.resolve() == args.target.resolve():
        parser.error("keep the original models in a separate directory")
    name = CAST / "classmates.glb"
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        prepare_raster(work)
        if args.check:
            print(verify(args.source / name, args.target / name, work))
        else:
            path = build(args.source / name, args.target, work)
            (args.target / name).write_bytes(path.read_bytes())
            print(path.stat().st_size, "bytes")


if __name__ == "__main__":
    main()
