"""Rebuild R05 pupils offline from the original v0.8.3 files, including the school rig."""

import argparse
import os
import subprocess
import tempfile
from pathlib import Path

from pupils.build import fit
from rotation_fit import budget_save
from sculpt_cast import CAST, HERE, checked

ACTORS = {
    "class_girl": "e29a3092e37334f5c9274f4d57c6a16bcd61a1ce0de4ee8aef3cc01547cb133a",
    "class_boy": "4551525379d0b2f81b4f5c05d7d465ee04d8db1df0ef250f4acd690df28f6790",
}


def build(role, source, target, work):
    name = CAST / (role + ".glb")
    actor = checked(source / name, ACTORS[role])
    fit(actor, work, guides=source / "guides")
    path = work / name.name
    budget_save(actor, path)
    if path.stat().st_size > (source / name).stat().st_size:
        raise ValueError(f"{role} exceeded original size")
    dest = target / name
    dest.parent.mkdir(exist_ok=True, parents=True)
    dest.write_bytes(path.read_bytes())
    print(role, path.stat().st_size, "bytes")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("target", type=Path)
    parser.add_argument("--only", choices=ACTORS, nargs="+", default=list(ACTORS))
    args = parser.parse_args()
    if args.source.resolve() == args.target.resolve():
        parser.error("keep the original models in a separate directory")
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        lib = work / "raster.so"
        subprocess.run(
            ["cc", "-O3", "-fPIC", "-shared", str(HERE / "boy/r05_fit.c"), "-lm", "-o", str(lib)],
            check=True,
        )
        os.environ["APPROVED_RASTER_LIB"] = str(lib)
        for role in args.only:
            build(role, args.source, args.target, work)


if __name__ == "__main__":
    main()
