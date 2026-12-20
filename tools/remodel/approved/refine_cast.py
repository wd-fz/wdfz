"""Replay the December portrait pass from pinned GLBs. No run-time dependencies."""

import argparse
import subprocess
import tempfile
from pathlib import Path

from finish_mesh import Finish
from rotation_fit import budget_save
from sculpt_cast import prepare_raster

from atelier import cast
from atelier.audit import CAST, PATTERN, READER, ROOT, SOURCE, original, validate
from atelier.complexion import crown, even

ROLES = ("lin", "shen", "qiao", "xu", "class_boy", "class_girl", "teacher")


def tips(locks):
    import numpy as np
    from meshutil import vertex_normals
    from pupils.row_hair import radial_cos
    from pupils.row_pose import aim, unit

    # Seven-section locks do not preserve the rapidly turning frames at the
    # tips. Parallel transport the root frame along the new chords.
    v = locks.v.reshape(40, 7, 4, 3)
    weak = radial_cos(locks.v, locks.t, 4).reshape(40, -1).min(1) < 0.30
    for j in np.flatnonzero(weak):
        seg = v[j]
        centre = seg.mean(1)
        step = unit(np.diff(centre, axis=0))
        tangents = unit(np.vstack([step[0], step[1:] + step[:-1], step[-1]]))
        radius = np.linalg.norm(seg - centre[:, None, :], axis=2).mean(1)
        u = unit(seg[0, 0] - centre[0])
        for i, t in enumerate(tangents):
            if i:
                u = aim(tangents[i - 1], t) @ u
            u = unit(u - (u @ t) * t)
            w = np.cross(u, t)
            seg[i] = centre[i] + np.array([u, w, -u, -w]) * radius[i]
    locks.normals[:] = vertex_normals(locks.v, locks.t)


def classroom(row, models, work):
    from pupils.row_reduce import GIRL, LIMITS, furniture, solve
    from sculpt_seated import pack

    props = furniture(Finish(ROOT / "assets/campus/architecture/furnishings.glb"))
    for p, r, limits in zip(
        row.parts,
        ("class_boy", "class_girl"),
        ({**LIMITS, "head": 6412}, {**GIRL, "head": 7740}),
        strict=True,
    ):
        actor = Finish(models / (r + ".glb"))
        pieces = solve(actor, props, work, limits=limits, fit_tips=tips)
        pack(row, p, actor, pieces)


def motion(role, path, work, frames):
    from check_sculpt import check_strap
    from faculty import verify as teacher
    from portrait import check_qiao, check_shen, check_xu
    from pupils import verify as student

    a = Finish(path)
    props = ROOT / "assets/campus/architecture/furnishings.glb"
    if role == "teacher":
        guide = original(READER, CAST / path.name, work)
        teacher.test(Finish(guide), a, frames, work)
    elif role == "lin":
        check_strap(a, max(11, frames))
    elif role == "shen":
        check_shen.test(a, frames)
    elif role == "qiao":
        check_qiao.test(a, frames)
    elif role == "xu":
        check_xu.test(a, frames)
        check_xu.classroom(a, props, frames)
    elif role == "classmates":
        subprocess.run(
            [
                "blender",
                "-b",
                "--factory-startup",
                "--python-exit-code",
                "1",
                "-P",
                str(Path(__file__).parent / "pupils/row_desks.py"),
                "--",
                str(path),
            ],
            check=True,
        )
    else:
        student.test(a, frames, props)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        help="Write into this model directory. Default: compare to the shipped assets.",
    )
    parser.add_argument(
        "--frames", type=int, default=0, help="Also check exported motion and furniture."
    )
    parser.add_argument(
        "--audit-only",
        action="store_true",
        help="Budget, topology and optional motion checks without regeneration",
    )
    parser.add_argument("roles", nargs="*")
    args = parser.parse_args()
    roles = args.roles or (*ROLES, "classmates")
    if set(roles) - set(ROLES) - {"classmates"}:
        parser.error("Unknown role")
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        models = args.output or work / "staged"
        if not args.audit_only:
            prepare_raster(work)
        for role in roles:
            rel = CAST / (role + ".glb")
            src = original(SOURCE, rel, work)
            target = models / rel.name
            if args.audit_only:
                target = (args.output or ROOT / CAST) / rel.name
            else:
                actor = Finish(src)
                if role == "classmates":
                    classroom(
                        actor,
                        models
                        if all(
                            (models / (p + ".glb")).exists() for p in ("class_boy", "class_girl")
                        )
                        else ROOT / CAST,
                        work,
                    )
                else:
                    if role in ("lin", "shen"):
                        cast.webbing(actor, Finish(original(PATTERN, rel, work)))
                    getattr(cast, role)(actor)
                    even(actor)
                    if role == "xu":
                        crown(actor)
                budget_save(actor, target)
            validate(src, target)
            if (
                args.output is None
                and not args.audit_only
                and (ROOT / rel).read_bytes() != target.read_bytes()
            ):
                raise ValueError(f"Replay mismatch: {role}")
            if args.frames:
                motion(role, target, work, args.frames)


if __name__ == "__main__":
    main()
