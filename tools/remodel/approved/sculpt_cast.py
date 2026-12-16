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
from portrait import lin, posture, qiao, shen, xu
from portrait.landmarks import landmarks
from rotation_fit import budget_save

HERE = Path(__file__).resolve().parent
CAST = Path("assets/characters/approved")
# Reject accidental second passes, and guide files from a different rig.
ROLES = {
    "xu": (
        xu,
        "ba99ce6b627a746eeb6df1029b5873a6ad70ce399a6c1f629aeb68e982a728a1",
        "f85819cd4713245c757d7870daabf08f57e542c0612b345bf32cb3368c714fd6",
    ),
    "qiao": (
        qiao,
        "247ec4034673fbeb457ef81def370947f500cb2e74cea5f4554b6d338536baa3",
        "8c3b6439e7fa8e0f8fa3a32f288bdc1315e9aad17ee64e899bbb713aa7bebbff",
    ),
    "shen": (
        shen,
        "2a4679c3afb4e6c03061b93851ec44026d7af5d619272386e40d6596dd62803d",
        "5e853c16bf22f65fc9537299ebe6eb9cdb3411f079601ba88228fce0e7a04699",
    ),
    "lin": (
        lin,
        "5a79af085deff101a4c1e8947c2c7f0f478403ef7144a2be92ded0c71f21180e",
        "44b85f85918934f63d9b48d680959e878a8a59c48307fe2915dab9eff0687405",
    ),
}


def prepare_raster(work):
    """Compile the UV rasterizer before the first import of boy.raster."""
    lib = work / "raster.so"
    subprocess.run(
        ["cc", "-O3", "-fPIC", "-shared", str(HERE / "boy/r05_fit.c"), "-lm", "-o", str(lib)],
        check=True,
    )
    os.environ["APPROVED_RASTER_LIB"] = str(lib)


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
    extra = module.prepare(actor, goal, t) if hasattr(module, "prepare") else {}
    np.savez(job, v=v, t=t, goal=goal, soften=soften, **extra)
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
        if role == "lin":
            fringe.lift_hair(actor)
        if role == "shen":
            shen.relief(actor, result["shell"])
        if role in ("qiao", "xu"):
            module.style(actor, back, t, result)
        mask = module.ear_mask(p, paired, result["v"], t)
        if role != "xu":
            posture.hands(actor, role)
        skin.material(actor, back, mask, result)
    if role == "shen":
        from portrait import frame

        frame.fit(actor)
        from portrait import uniform

        uniform.lay_lapel(actor)
        uniform.tailor(actor)
        from portrait import satchel

        satchel.sling(actor)
    if role == "lin":
        collar.raise_collar(actor)
        camera.fastening(actor)
        camera.leather(actor)
        camera.tailor(actor)
        camera.tailor(actor, normal=True)
        collar.attach_polo(actor)
    if role == "qiao":
        from portrait import watch

        watch.fit(actor)
        qiao.costume(actor)
    if role == "xu":
        xu.costume(actor)
    else:
        posture.fit(actor, role)
    if role == "lin":
        camera.seam(actor)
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
        prepare_raster(work)
        for role in args.only:
            build(role, args.source, args.guides, args.target, work)


if __name__ == "__main__":
    main()
