"""Rebuild the X08 cinematic meshes and check their live poses and X09 proportions."""

import argparse
import subprocess
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from atelier import pigment
from check_rotations import area, widths
from closeup.build import BASE, SOURCES, generate
from finish_mesh import Finish
from PIL import Image
from sculpt_cast import prepare_raster


def check(source, dest):
    before, after = Finish(source), Finish(dest)
    if dest.stat().st_size > source.stat().st_size:
        raise ValueError(f"{dest.name}: byte budget")
    for key in ("nodes", "skins", "animations", "textures"):
        if before.doc.get(key) != after.doc.get(key):
            raise ValueError(f"{dest.name}: modified {key}")
    for i, j in enumerate(before.doc["images"]):
        old, new = before.g.image_bytes(i), after.g.image_bytes(i)
        with Image.open(BytesIO(old)) as a, Image.open(BytesIO(new)) as b:
            if len(new) > len(old) or (a.size, a.mode, a.format) != (b.size, b.mode, b.format):
                raise ValueError(f"{dest.name}: image {i} budget")
    tris = 0
    for p, q in zip(before.parts, after.parts, strict=True):
        if p["material"] != q["material"] or p.keys() != q.keys():
            raise ValueError(f"{dest.name}: surface layout")
        for k in ("POSITION", "indices"):
            if len(q[k]) > len(p[k]):
                raise ValueError(f"{dest.name}: {k} budget")
        if (
            any(not np.isfinite(v).all() for k, v in q.items() if k != "material")
            or np.linalg.norm(area(q), axis=1).min() <= 1.0e-12
        ):
            raise ValueError(f"{dest.name}: invalid geometry")
        if "WEIGHTS_0" in q and not np.allclose(q["WEIGHTS_0"].sum(1), 1.0, atol=1.0e-4):
            raise ValueError(f"{dest.name}: non-normalized weights")
        tris += len(q["indices"])
    ratio = np.min(widths(after.parts) / widths(before.parts))
    if ratio < 0.95:
        raise ValueError(f"{dest.name}: projected collapse")
    print(
        f"{dest.name}: {tris} triangles, minimum horizontal span ratio {ratio:.4f}, {source.stat().st_size} → {dest.stat().st_size} bytes"
    )


def inspect(target, work, frames):
    cmd = [
        "godot",
        "--headless",
        "--path",
        str(target),
        "--script",
        "res://tools/remodel/approved/closeup/sample.gd",
        "--",
        str(work.resolve()),
        str(frames),
    ]
    result = subprocess.run(
        cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=120
    )
    if "ERROR:" in result.stdout or "X09 scales checked" not in result.stdout:
        raise ValueError(result.stdout)
    print(result.stdout.strip())
    subprocess.run(
        [
            "blender",
            "-b",
            "--factory-startup",
            "-t",
            "3",
            "--python-exit-code",
            "1",
            "-P",
            str(Path(__file__).parent / "closeup" / "sweep.py"),
            "--",
            str(work),
            str(frames),
        ],
        check=True,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="v0.8.3 source checkout")
    parser.add_argument("target", type=Path, help="working game checkout")
    parser.add_argument("--check", action="store_true", help="compare with the delivered assets")
    parser.add_argument(
        "--godot", action="store_true", help="run the cinematic poses on imported meshes"
    )
    parser.add_argument("--frames", type=int, default=33, help="samples per motion")
    args = parser.parse_args()
    if args.frames < 3:
        parser.error("at least 3 samples are required")
    if args.godot and not args.check:
        parser.error("--godot requires --check")
    if (args.source / BASE).resolve() == (args.target / BASE).resolve():
        parser.error("keep a separate checkout of the originals")
    with TemporaryDirectory() as directory:
        work = Path(directory)
        prepare_raster(work)
        generate(args.source, work)
        paths = [BASE / (name + ".glb") for name in SOURCES]
        for path in paths:
            pigment.apply(work / path.name, "X")
            check(args.source / path, work / path.name)
            if args.check and (work / path.name).read_bytes() != (args.target / path).read_bytes():
                raise ValueError(f"{path}: different rebuild")
        if args.godot:
            inspect(args.target, work, args.frames)
        if not args.check:
            (args.target / BASE).mkdir(parents=True, exist_ok=True)
            for path in paths:
                (args.target / path).write_bytes((work / path.name).read_bytes())


if __name__ == "__main__":
    main()
