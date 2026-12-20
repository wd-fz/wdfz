"""Fit and audit the X07 window and mirror pupils as a pair."""

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

from atelier import pigment
from pane.build import ROLES, generate
from sculpt_cast import prepare_raster
from wraith.imported import capture
from wraith.verify import inspect_model


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="clean v0.8.3 checkout")
    parser.add_argument("target", type=Path, help="working game checkout")
    parser.add_argument("--check", action="store_true", help="rebuild, compare and sample motion")
    parser.add_argument("--frames", type=int, default=17, help="poses per clip for --check")
    parser.add_argument("--godot", action="store_true", help="inspect imported poses as well")
    args = parser.parse_args()
    if args.godot and not args.check:
        parser.error("--godot requires --check")
    if args.frames < 3:
        parser.error("at least three samples per clip are required")
    specs = ROLES
    for spec in specs:
        if (args.source / spec.model).resolve() == (args.target / spec.model).resolve():
            parser.error("use a separate directory for the originals")

    with TemporaryDirectory() as folder:
        work = Path(folder)
        prepare_raster(work)
        files = generate(args.source, work)
        for spec, f in zip(specs, files, strict=True):
            pigment.apply(f, "X")
            if f.stat().st_size > (args.source / spec.model).stat().st_size:
                raise ValueError(f"{spec.actor} file budget exceeded")
            if args.check and f.read_bytes() != (args.target / spec.model).read_bytes():
                raise ValueError(f"{spec.actor} rebuild differs from the delivered mesh")
        for spec, f in zip(specs, files, strict=True):
            if args.check:
                inspect_model(
                    args.source / spec.model, args.target / spec.model, work, args.frames, spec
                )
                if args.godot:
                    capture(args.target, work, args.frames, spec)
            else:
                path = args.target / spec.model
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(f.read_bytes())
                print(path, path.stat().st_size, "bytes")


if __name__ == "__main__":
    main()
