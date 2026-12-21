"""Replay the X01–06 fittings, with optional Blender and Godot contact tests."""

import argparse
import tempfile
from pathlib import Path

import numpy as np
from atelier import expressions, pigment
from atelier.audit import PATTERN, ROOT, SOURCE, original, validate
from atelier.figures import FIGURES, FORM, fit
from clearance import Rig
from finish_mesh import Finish
from rotation_fit import budget_save
from sculpt_cast import prepare_raster


def check_poses(actor, source, work, frames):
    from echo import inspect_fit
    from ledge import survey
    from sculpt_corridor_shadow import X03
    from sculpt_garage_shadow import X02
    from sculpt_other_teacher import X04
    from sculpt_perimeter_watcher import X06
    from wraith import verify

    table = (verify.X01, X02, X03, X04, inspect_fit.STANDING, inspect_fit.SITTING, X06)
    spec = next(s for s in table if s.actor == actor.role)
    is_pupil = spec in (inspect_fit.STANDING, inspect_fit.SITTING)
    # The pinned source already has the ponytail as a child, so compare all nodes.
    verify.layout(Finish(source), actor, spec)
    if is_pupil and actor.doc["nodes"][-1] != inspect_fit.attachment(spec):
        raise ValueError("X05 elastic anchor changed")
    sequence = {}
    if spec != inspect_fit.SITTING:
        rig = Rig(actor.g)
        for clip in actor.doc["animations"]:
            m = np.stack([rig.pose(clip, t) for t in np.linspace(0.0, 1.0, max(257, frames))])
            anchor = m[:, 4] @ np.linalg.inv(rig.ibm[4].astype(float))
            sequence[clip["name"].removesuffix("_loop")] = np.concatenate(
                [m, anchor[:, None]], axis=1
            )
    if is_pupil:
        origin = actor.doc["nodes"][2 if spec == inspect_fit.SITTING else 25]["translation"]
        inspect_fit.sample(actor.parts, sequence, origin, spec, work, frames)
    else:
        verify.test(actor.parts, sequence, work, frames, spec)
    if spec == X06:
        survey.check(actor.parts, spec, ROOT, work)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--unpainted", action="store_true", help="Export geometry before the RGB fit"
    )
    parser.add_argument(
        "--output",
        type=Path,
        help="Write to this directory instead of comparing with the working tree.",
    )
    parser.add_argument(
        "--frames", type=int, default=0, help="Also sample animation and scene contacts."
    )
    parser.add_argument("roles", nargs="*")
    args = parser.parse_args()
    if args.unpainted and not args.output:
        parser.error("--unpainted requires --output")
    if set(args.roles) - set(FORM):
        parser.error("Unknown figure")
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        prepare_raster(work)
        for role in args.roles or FORM:
            rel = FIGURES / (role + ".glb")
            source = original(SOURCE, rel, work)
            actor = Finish(source)
            reference = None
            if role in ("teacher", "perimeter", "roam", "corridor"):
                reference = Finish(original(PATTERN, rel, work))
            fit(actor, reference)
            expressions.sculpt(actor)
            staged = (args.output or work) / rel.name
            budget_save(actor, staged)
            if not args.unpainted:
                pigment.apply(staged, "X")
            validate(source, staged)
            if args.output is None and staged.read_bytes() != (ROOT / rel).read_bytes():
                raise ValueError(f"{role} failed replay")
            if args.frames:
                check_poses(Finish(staged), source, work, args.frames)


if __name__ == "__main__":
    main()
