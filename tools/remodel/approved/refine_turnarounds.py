"""Rebuild a set of turnarounds in an offline workspace, or audit the shipped models.

Requires the SHA-verified sheets, a Git object database containing the pinned
source, and a display for the same Godot renderer used by capture_people.py.
Original frames are never used as replacement renders.
"""

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

import cv2
from atelier.audit import CAST, ROOT, SOURCE, original, validate
from capture_people import capture
from fidelity.frames import Observations
from finish_mesh import Finish
from refine_cast import motion
from review_turnarounds import write_report
from rotation_fit import budget_save
from sculpt_cast import prepare_raster

BASE = "e2016c7755c447356a4335ee1f2a70e15fbef880"
CAST_ROLES = ("lin", "shen", "qiao", "xu", "class_boy", "class_girl", "teacher")
ROUNDS = ((1.0, 37.0), (1.24, 32.0), (1.12, 23.0))


def verify(src, asset, work, frames):
    from glbio import Glb

    source = Glb(src)
    result = Glb(asset)
    validate(src, asset)
    for i, spec in enumerate(source.doc.get("images", [])):
        if "uri" not in spec and len(result.image_bytes(i)) > len(
            source.image_bytes(i)
        ):
            raise ValueError(
                f"{asset.name}: embedded image {i} exceeds its byte ceiling"
            )
    validate(original(SOURCE, CAST / asset.name, work), asset)
    if frames:
        motion(asset.stem, asset, work, frames)
        if asset.stem in ("lin", "shen"):
            from fidelity.verify import check_panels

            check_panels(Finish(asset), max(frames, 11))
        if asset.stem == "xu":
            from portrait.check_xu import roots

            roots(Finish(asset))
        if asset.stem == "lin":
            from fidelity.verify import lin

            lin(Finish(asset), max(frames, 11))


def develop(actor, family, observations, frames, stage):
    from fidelity import light

    shots = light.parameters(actor.role, family, frames)
    data = list(observations.materials(actor.role, family, shots, frames))
    if not data:
        raise ValueError(f"No material samples for {actor.role}")
    parts, views = light.prepare(actor, family, data)
    textures = {
        actor.source(p)
        for p in actor.parts
        if "Book" not in p["material"] and actor.source(p) is not None
    }
    gain, ceiling = ROUNDS[stage]
    for j in sorted(textures):
        if actor.doc["images"][j].get("mimeType") == "image/jpeg":
            light.fit(actor, parts, views, j, gain, ceiling, stage)


def compare_front(rows):
    failures = []
    for row in rows:
        if row["angle"] not in ("front", "close"):
            continue
        for key in (
            "different",
            "absolute_rgb",
            "iou",
            "subject",
            "head",
            "face",
            "crown",
        ):
            delta = row["after_" + key] - row["before_" + key]
            if delta < 0 if key == "iou" else delta > 0:
                failures.append((row["actor"], row["angle"], key, delta))
    if failures:
        raise ValueError(f"Front guard: {failures}")


def classroom(models, work, audit, frames):
    """Rebuild both reduced, seated surfaces, using their own source ceilings."""
    from fidelity.packing import seat_scans
    from pupils.row_reduce import GIRL, LIMITS, furniture, solve
    from refine_cast import tips
    from sculpt_seated import pack

    name = "classmates.glb"
    base = original(BASE, CAST / name, work)
    if not audit:
        row = Finish(base)
        props = furniture(Finish(ROOT / "assets/campus/architecture/furnishings.glb"))
        for p, role, limits in zip(
            row.parts,
            ("class_boy", "class_girl"),
            ({**LIMITS, "head": 6320}, {**GIRL, "head": 7620}),
            strict=True,
        ):
            actor = Finish(models / (role + ".glb"))
            if role == "class_boy":
                # The reduced model sews a new neckline in the seated
                # frame (row_collar.tailor). Starting with a second,
                # already raised lapel would push it into the zipper.
                # Use identical skin and hair, with the stand-up collar
                # field disabled. Keep the final painted UV layers.
                from fidelity.shape import cast

                form = Finish(original(BASE, CAST / (role + ".glb"), work))
                cast(form, seated=True)
                for skin, pattern in zip(actor.parts, form.parts, strict=True):
                    for channel in ("POSITION", "NORMAL", "TANGENT"):
                        if channel in pattern:
                            skin[channel][:] = pattern[channel]
            pieces = solve(actor, props, work, limits=limits, fit_tips=tips)
            # pack limits vertices, triangles and compressed atlas against
            # the corresponding old surface before replacing its arrays.
            pack(row, p, actor, pieces, recode=seat_scans)
        budget_save(row, models / name)
    verify(base, models / name, work, frames)


def roster(args, work):
    from fidelity import shape

    models = args.output / "models"
    captures = args.output / "frames"
    actors = args.roles or CAST_ROLES
    inputs = {}
    for role in actors:
        inputs[role] = original(BASE, CAST / (role + ".glb"), work)
    before = args.output / "before"
    capture(before / "R", args.godot, actors, work / BASE / CAST)
    observations = Observations(args.references, before)
    if not args.audit:
        stage = work / "sculpt"
        for role in actors:
            actor = Finish(inputs[role])
            shape.cast(actor)
            budget_save(actor, stage / inputs[role].name)
            validate(inputs[role], stage / inputs[role].name)
        for order in range(len(ROUNDS)):
            frames = work / str(order)
            capture(frames / "R", args.godot, actors, stage)
            dest = models if order == len(ROUNDS) - 1 else frames / "baked"
            for role in actors:
                filename = inputs[role].name
                actor = Finish(stage / filename)
                develop(actor, "R", observations, frames, order)
                budget_save(actor, dest / filename)
            stage = dest
        if "class_boy" in actors:
            # R05 and X09 load the same character. Solve both lighting
            # conditions on the existing suit before cutting the seated copy.
            from fidelity import shared_uniform
            from fidelity.assets import Asset
            from refine_night import capture as capture_height

            knit = work / "class_uniform"
            capture(knit / "R", args.godot, ["class_boy"], models)
            capture_height(knit, models, ["class_boy"])
            path = models / "class_boy.glb"
            pupil = Asset(path)
            cloth = shared_uniform.estimate(pupil, observations, knit)
            shared_uniform.patch(pupil, shared_uniform.fit(cloth, gain=0.8))
            budget_save(pupil, path)
    else:
        models = ROOT / CAST
    for role in actors:
        verify(inputs[role], models / inputs[role].name, work, args.frames)
    if args.classroom:
        classroom(models, work, args.audit, args.frames)
    capture(captures / "R", args.godot, actors, models)
    if args.turn:
        from fidelity.turn import turn

        for role in actors:
            turn(work / BASE / CAST, before, role, args.godot)
            turn(models, captures, role, args.godot)
    rows = [row for role in actors for row in observations.diagnostics(role, captures)]
    write_report(rows, args.output / "portraits.csv")
    compare_front(rows)
    print(
        "Frontal diagnostics passed. Use review_turnarounds.py for the full 285-window RGB gate."
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("references", type=Path)
    p.add_argument("output", type=Path, help="Fresh offline directory outside the game")
    p.add_argument(
        "--audit", action="store_true", help="Use checked-in GLBs instead of re-fitting"
    )
    p.add_argument("--godot", default="godot")
    p.add_argument(
        "--turn",
        action="store_true",
        help="Also capture 14 views per model and version",
    )
    p.add_argument(
        "--frames", type=int, default=0, help="Motion samples per clip, e.g. 7"
    )
    p.add_argument("--roles", nargs="+", choices=CAST_ROLES)
    p.add_argument(
        "--classroom", action="store_true", help="Also process the seated crowd"
    )
    args = p.parse_args()
    if (
        args.classroom
        and args.roles
        and not {"class_boy", "class_girl"}.issubset(args.roles)
    ):
        p.error("--classroom requires both classmates")
    if args.output.resolve().is_relative_to(ROOT) or (
        args.output.exists() and any(args.output.iterdir())
    ):
        p.error("Use an empty directory outside the Godot project")
    if args.frames < 0 or (args.roles and len(args.roles) != len(set(args.roles))):
        p.error("Invalid frame count or duplicate role")
    cv2.setNumThreads(1)
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        if not args.audit:
            prepare_raster(work)
        roster(args, work)


if __name__ == "__main__":
    main()
