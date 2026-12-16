"""Rebuild the R06 teacher from v0.8.3 and the archived correspondence cage."""

import argparse
import tempfile
from pathlib import Path

from faculty.build import generate
from sculpt_cast import CAST, prepare_raster


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("target", type=Path)
    parser.add_argument(
        "--check", action="store_true", help="replay and test the supplied result in place"
    )
    parser.add_argument(
        "--frames", type=int, default=13, help="pose samples per animation for --check"
    )
    args = parser.parse_args()
    if args.frames < 3:
        parser.error("sample at least three frames")
    if (args.source / CAST).resolve() == (args.target / CAST).resolve():
        parser.error("keep the original models in a separate directory")
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        prepare_raster(work)
        if args.check:
            from faculty.verify import replay

            name = CAST / "teacher.glb"
            print(replay(args.source / name, args.target / name, work, args.frames))
            return
        output = generate(args.source, work)
        dest = args.target / CAST / output.name
        dest.parent.mkdir(exist_ok=True, parents=True)
        dest.write_bytes(output.read_bytes())
        print(dest, dest.stat().st_size, "bytes")


if __name__ == "__main__":
    main()
