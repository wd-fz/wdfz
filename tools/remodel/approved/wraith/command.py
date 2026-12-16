"""Shared rebuild and verification command for the two 23-bone figures."""

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

from sculpt_cast import prepare_raster

from .verify import inspect_model


def run(description, generate, spec):
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("source", type=Path, help="clean v0.8.3 checkout")
    parser.add_argument("target", type=Path, help="working tree with the fitted model")
    parser.add_argument(
        "--check", action="store_true", help="rebuild, compare and sample both clips"
    )
    parser.add_argument("--frames", type=int, default=17, help="poses per clip for --check")
    parser.add_argument(
        "--godot", action="store_true", help="also inspect the Godot-imported surfaces and motion"
    )
    args = parser.parse_args()
    if args.godot and not args.check:
        parser.error("--godot requires --check")
    if args.frames < 3:
        parser.error("at least three samples per clip are required")
    source = args.source / spec.model
    target = args.target / spec.model
    if source.resolve() == target.resolve():
        parser.error("use a separate directory for the original")
    with TemporaryDirectory() as folder:
        work = Path(folder)
        prepare_raster(work)
        output = generate(args.source, work)
        if output.stat().st_size > source.stat().st_size:
            raise ValueError(f"{spec.actor} file budget exceeded")
        if args.check:
            if output.read_bytes() != target.read_bytes():
                raise ValueError(f"{spec.actor} rebuild differs from the delivered mesh")
            inspect_model(source, target, work, args.frames, spec)
            if args.godot:
                from .imported import capture

                capture(args.target, work, args.frames, spec)
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(output.read_bytes())
            print(target, target.stat().st_size, "bytes")
