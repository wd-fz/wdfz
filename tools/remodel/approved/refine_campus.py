"""Rebuild and verify all 48 campus libraries after the wrist fitting.

By default only compare. Use --output STAGING to write paths relative to
the repository root. This stage never replaces a working model in place.
"""

import argparse
import tempfile
from pathlib import Path

import numpy as np
from atelier.audit import ROOT, original
from check_rotations import area, widths
from fidelity import campus, catalogue, coachwork, falling, visions
from fidelity.streams import share
from glbio import Glb
from relief import pack
from rotation_fit import budget_save

BASE = "6db38174ed670f994f22643c9fbdd7954e027acc"
FALLING_ORIGINAL = "d0e5d9078760a9a97ee4f157ace392a4688cb368"
CAMPUS = Path("assets/campus")


def files():
    for group in ("props", "architecture", "anomalies/falling", "fx"):
        for path in sorted((ROOT / CAMPUS / group).rglob("*.glb")):
            yield path.relative_to(ROOT)


def compact(source, dest):
    # Preserve all names and streams in the old asset. Remove redundant
    # bounds of vertex colours, normals and UVs only when the new float32
    # position bounds require extra decimal places.
    share(dest, small_first=True)
    if dest.stat().st_size > source.stat().st_size or (
        source.parent.parent.name == "falling" and source.stem != "cup"
    ):
        model = Glb(dest)
        for mesh in model.doc["meshes"]:
            for spec in mesh["primitives"]:
                for name, index in spec["attributes"].items():
                    if name == "POSITION":
                        continue
                    field = model.doc["accessors"][index]
                    field.pop("min", None)
                    field.pop("max", None)
        pack(model, dest, {})
        share(dest, small_first=True)


def build(source, dest, work):
    a = campus.CampusAsset(source)
    rich = "approved" in source.parts
    if source.stem == "garage_vehicle":
        coachwork.fit(a, rich)
    elif source.stem in ("school_objects", "school_fixtures"):
        catalogue.catalogue(a, rich)
    elif source.parent.name == "fx":
        visions.apply(a)
    elif source.parent.parent.name == "falling":
        reference = original(FALLING_ORIGINAL, source.relative_to(work / BASE), work)
        falling.shape(a, reference)
    else:
        campus.apply(a)
    budget_save(a, dest)
    if source.stem == "cola":
        falling.anodize(dest)
    compact(source, dest)


def verify(source, dest):
    a = Glb(source)
    b = Glb(dest)
    if dest.stat().st_size > source.stat().st_size:
        raise ValueError(f"Package grew: {source}")
    for key in ("materials", "textures", "nodes", "images", "animations", "skins"):
        if a.doc.get(key) != b.doc.get(key):
            raise ValueError(f"Changed {key}: {source}")
    for i, item in enumerate(a.doc.get("images", [])):
        if "bufferView" in item and a.image_bytes(i) != b.image_bytes(i):
            raise ValueError(f"Unexpected texture change: {source} #{i}")
    for i, (u, v) in enumerate(zip(a.primitives(), b.primitives(), strict=True)):
        if u["material"] != v["material"] or any(
            len(u[k]) < len(v[k]) for k in ("POSITION", "indices")
        ):
            raise ValueError(f"Surface budget: {source} #{i}")
        if any(
            not np.all(np.isfinite(q)) for q in v.values() if isinstance(q, np.ndarray)
        ):
            raise ValueError(f"Non-finite: {source} #{i}")
        if v["indices"].max() >= len(v["POSITION"]):
            raise ValueError(f"Index: {source} #{i}")
        if np.array_equal(u["indices"], v["indices"]):
            before, after = area(u), area(v)
            if np.any(
                ((before * after).sum(1) <= 0) & ((before * before).sum(1) > 1.0e-24)
            ):
                raise ValueError(f"New collapsed or reversed triangle: {source} #{i}")
        elif source.stem not in ("furnishings", "garage_vehicle"):
            raise ValueError(f"Unexpected remesh: {source} #{i}")
    if (widths(b.primitives()) < 0.95 * widths(a.primitives())).any():
        raise ValueError(f"Profile: {source}")
    if source.stem == "smile":
        old, new = a.primitives()[0], b.primitives()[0]
        keep = visions.expression(old)
        assert np.array_equal(keep, visions.expression(new))
        for name in ("POSITION", "NORMAL", "COLOR_0"):
            assert np.array_equal(old[name][keep], new[name][keep])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.output and args.output.resolve() == ROOT:
        parser.error("Supply a staging directory")
    paths = list(files())
    if len(paths) != 48:
        raise ValueError("Incomplete campus catalogue")
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        for rel in paths:
            source = original(BASE, rel, work)
            dest = (args.output or work / "rebuilt") / rel
            build(source, dest, work)
            verify(source, dest)
            if not args.output and dest.read_bytes() != (ROOT / rel).read_bytes():
                raise ValueError(f"Replay differs: {rel}")
            print(rel, dest.stat().st_size - source.stat().st_size, flush=True)
    print("48 campus GLBs", "staged" if args.output else "replayed byte for byte")


if __name__ == "__main__":
    main()
