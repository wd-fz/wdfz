"""Sculpt the approved cast offline. Input is an unmodified v0.8.3 asset tree.

The archived construction cages only supply correspondence around the helix.
They are never copied into the project. Run from the repository root, with
a separate destination. See tools/remodel/README.md for exact inputs.
"""

import argparse
import hashlib
import os
import subprocess
import tempfile
from pathlib import Path

import numpy as np

from finish_mesh import Finish, ease, unit
from portrait import lin
from portrait.landmarks import landmarks
from rotation_fit import budget_save

HERE = Path(__file__).resolve().parent
CAST = Path("assets/characters/approved")
# Reject accidental second passes, and guide files from a different rig.
ROLES = {
    "lin": (
        lin,
        "5a79af085deff101a4c1e8947c2c7f0f478403ef7144a2be92ded0c71f21180e",
        "44b85f85918934f63d9b48d680959e878a8a59c48307fe2915dab9eff0687405",
    ),
}


def checked(path, sha):
    if hashlib.sha256(path.read_bytes()).hexdigest() != sha:
        raise ValueError(f"Unexpected construction input: {path}")
    return Finish(path)


def build(role, source, guides, target, work):
    from portrait import camera, collar, fringe, skin

    module, sha, cage = ROLES[role]
    name = role + ".glb"
    actor = checked(source / CAST / name, sha)
    guide = checked(guides / name, cage)
    v, t, back, p, paired = landmarks(actor, guide)
    goal, pinna = module.target(v, t, p, paired)
    x, y, z = goal.T
    soften = (
        ease((abs(x) - 30) / 24)
        * ease((z + 116) / 36)
        * ease((y - 1475) / 55)
        * ease((1677 - y) / 55)
        * (1 - pinna) ** 2
    )
    job = work / (role + ".work.npz")
    np.savez(job, v=v, t=t, goal=goal, soften=soften)
    subprocess.run(
        [
            "blender",
            "--background",
            "--factory-startup",
            "--python-exit-code",
            "1",
            "--python",
            str(HERE / "portrait/sculpt.py"),
            "--",
            str(job),
        ],
        check=True,
    )
    with np.load(job.with_suffix(".finish.npz")) as result:
        part = actor.by_name("Skin")
        keep = np.flatnonzero((back >= 0) & (result["v"][back, 1] > 1400))
        n = result["normal"][back[keep]]
        part["POSITION"][keep] = result["v"][back[keep]] / 1000
        part["NORMAL"][keep] = n
        if "TANGENT" in part:
            tan = part["TANGENT"][keep, :3]
            part["TANGENT"][keep, :3] = unit(tan - n * (tan * n).sum(1, keepdims=True))
        fringe.lift_hair(actor)
        mask = module.ear_mask(p, paired, result["v"], t)
        skin.material(actor, back, mask, result)
    if role == "lin":
        collar.raise_collar(actor)
        camera.fastening(actor)
        camera.leather(actor)
        camera.tailor(actor)
        camera.tailor(actor, normal=True)
        collar.attach_polo(actor)
    path = work / name
    budget_save(actor, path)
    if path.stat().st_size > (source / CAST / name).stat().st_size:
        raise ValueError(f"File size exceeded for {role}")
    (target / CAST).mkdir(exist_ok=True, parents=True)
    (target / CAST / name).write_bytes(path.read_bytes())
    print(role, path.stat().st_size, "bytes")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("guides", type=Path)
    parser.add_argument("target", type=Path)
    parser.add_argument("--only", choices=ROLES, nargs="+", default=list(ROLES))
    args = parser.parse_args()
    if args.source.resolve() == args.target.resolve():
        parser.error("keep the inputs separate from the destination")
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        lib = work / "raster.so"
        subprocess.run(
            ["cc", "-O3", "-fPIC", "-shared", str(HERE / "boy/r05_fit.c"), "-lm", "-o", str(lib)],
            check=True,
        )
        os.environ["APPROVED_RASTER_LIB"] = str(lib)
        for role in args.only:
            build(role, args.source, args.guides, args.target, work)


if __name__ == "__main__":
    main()
