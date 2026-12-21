"""Reconstruct X01–X09 from pinned, skinned sources and inspect the native views.

The common-height and scaled pairs use the normal R05 classmate and the
same live X01/X02 assets. No camera-side replacements or scaled mesh copies.
"""

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import cv2
from atelier.audit import CAST, ROOT, SOURCE, original, validate
from atelier.figures import FIGURES, FORM
from fidelity.assets import Asset
from fidelity.frames import Observations
from fidelity.packing import compact
from refine_turnarounds import BASE, ROUNDS, develop
from review_turnarounds import compare, summary, windows, write_report
from rotation_fit import budget_save
from sculpt_cast import prepare_raster

GLASS = ("x07", "x07b")
BUSTS = ("mouthless", "wide", "offset")
CLOSE = (*BUSTS, "hand")
ROLES = (*FORM, *GLASS, *CLOSE)
TOOLS = Path(__file__).resolve().parent


def capture(folder, models, roles):
    env = dict(os.environ, WDFZ_NATIVE_CELLS="1", WDFZ_CAPTURE_DEFORMATION="1")
    subprocess.run(
        [
            sys.executable,
            str(TOOLS / "entities/capture.py"),
            str(folder / "X"),
            *roles,
            "--models",
            str(models),
        ],
        env=env,
        check=True,
    )


def sculpt(source, target):
    from fidelity import cinema, glass, groom, iris, night, unfold

    actor = Asset(source)
    name = actor.role
    if name in FORM:
        night.sculpt(actor)
    elif name in GLASS:
        glass.silhouette(actor)
    elif name in CLOSE:
        cinema.sculpt(actor)
    else:
        raise ValueError(name)
    if name != "hand":
        groom.groom(actor)
    if name in BUSTS:
        cinema.temples(actor)
        for i in (3, 4, len(actor.parts) - 1):
            unfold.repair(actor.parts[i])
        unfold.blended(actor.parts[0])
        iris.study(actor)
    elif name in GLASS:
        glass.glaze(actor, 1.16)
    budget_save(actor, target)
    compact(Asset(target), target, source)
    validate(source, target)


def fitted(args, roles, inputs, observations, work):
    from fidelity.weave import schoolmate

    stage = work / "sculpt"
    dest = args.output / "models"
    for role in roles:
        source = inputs[role]
        sculpt(source, stage / source.name)
    active = [r for r in roles if r not in (*GLASS, "sit")]
    for i in range(len(ROUNDS)):
        if not active:
            break
        folder = work / str(i)
        capture(folder, stage, active)
        next_models = dest if i == len(ROUNDS) - 1 else folder / "models"
        for r in active:
            filename = inputs[r].name
            actor = Asset(stage / filename)
            develop(actor, "X", observations, folder, i)
            budget_save(actor, next_models / filename)
            validate(inputs[r], next_models / filename)
        stage = next_models
    for role in roles:
        source = work / "sculpt" / inputs[role].name
        if role in GLASS:
            shutil.copyfile(source, dest / source.name)
        if role == "sit":
            seated = Asset(source)
            schoolmate(Asset(dest / "person.glb"), Asset(inputs["person"]), seated)
            budget_save(seated, dest / source.name)
    return dest


def check(role, source, created, work, frames):
    from fidelity.glass import animate
    from glbio import Glb
    from refine_figures import check_poses
    from sculpt_closeup import check as closeup_check

    validate(source, created)
    validate(original(SOURCE, FIGURES / created.name, work), created)
    a, b = Glb(source), Glb(created)
    for i, j in enumerate(a.doc["images"]):
        if "uri" not in j and len(b.image_bytes(i)) > len(a.image_bytes(i)):
            raise ValueError(f"{role} image {i} exceeded its budget")
    if role in CLOSE:
        closeup_check(source, created)
    elif frames:
        with TemporaryDirectory(dir=work) as scratch:
            verify = animate if role in GLASS else check_poses
            verify(Asset(created), source, Path(scratch), frames)


def engine(roles, work, frames):
    """Read back real imported arrays, blends, finger poses and X09 scale."""
    from echo import inspect_fit
    from pane.build import ROLES as window_pair
    from sculpt_closeup import inspect
    from sculpt_corridor_shadow import X03
    from sculpt_garage_shadow import X02
    from sculpt_other_teacher import X04
    from sculpt_perimeter_watcher import X06
    from wraith.imported import capture as probe
    from wraith.verify import X01

    for spec in (
        X01,
        X02,
        X03,
        X04,
        inspect_fit.STANDING,
        inspect_fit.SITTING,
        X06,
        *window_pair,
    ):
        if spec.actor not in roles:
            continue
        with TemporaryDirectory(dir=work) as temp:
            directory = Path(temp)
            if spec in (inspect_fit.STANDING, inspect_fit.SITTING):
                actor = Asset(ROOT / spec.model)
                anchor = actor.doc["nodes"][2 if spec.actor == "sit" else 25][
                    "translation"
                ]
                parts, clips = inspect_fit.imported(
                    ROOT, directory, frames, spec, actor
                )
                inspect_fit.sample(parts, clips, anchor, spec, directory, frames)
            else:
                probe(ROOT, directory, frames, spec)
    if set(roles) & set(CLOSE):
        with TemporaryDirectory(dir=work) as temp:
            for r in CLOSE:
                file = ROOT / FIGURES / (r + ".glb")
                shutil.copyfile(file, Path(temp) / file.name)
            inspect(ROOT, Path(temp), frames)


def run(args, work):
    roles = args.roles or ROLES
    inputs = {r: original(BASE, FIGURES / (r + ".glb"), work) for r in roles}
    source = work / BASE / FIGURES
    view_roles = list(roles)
    if not args.roles:
        shutil.copyfile(
            original(BASE, CAST / "class_boy.glb", work), source / "class_boy.glb"
        )
        view_roles.append("class_boy")
    before = args.output / "before"
    capture(before, source, view_roles)
    observations = Observations(args.references, before)
    directory = args.output / "models"
    directory.mkdir(parents=True)
    if args.audit:
        for r in roles:
            name = inputs[r].name
            shutil.copyfile(ROOT / FIGURES / name, directory / name)
    else:
        fitted(args, roles, inputs, observations, work)
    for r in roles:
        check(r, inputs[r], directory / inputs[r].name, work, args.frames)
    if args.engine:
        engine(roles, work, args.frames)
    if "class_boy" in view_roles:
        shutil.copyfile(ROOT / CAST / "class_boy.glb", directory / "class_boy.glb")
    frames = args.output / "frames"
    capture(frames, directory, view_roles)
    shots = [
        v
        for v in windows()
        if v[0].startswith("X") and v[1].rsplit("-", 1)[0] in view_roles
    ]
    if not args.roles and len(shots) != 40:
        raise ValueError("Missing X views")
    rows = compare(observations.files, before, frames, shots)
    write_report(rows, args.output / "figures.csv")
    summary(rows)
    for row in rows:
        if (
            row["after_different"] > row["before_different"]
            or row["after_absolute_rgb"] > row["before_absolute_rgb"]
        ):
            print(
                "Inspect",
                row["view"],
                "pixels",
                row["after_different"] - row["before_different"],
                "absolute RGB",
                row["after_absolute_rgb"] - row["before_absolute_rgb"],
            )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("references", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--roles", choices=ROLES, nargs="+")
    parser.add_argument(
        "--audit", action="store_true", help="Use the models checked into this tree"
    )
    parser.add_argument(
        "--frames",
        type=int,
        default=0,
        help="Samples per source clip, zero skips animation",
    )
    parser.add_argument(
        "--engine",
        action="store_true",
        help="With --audit, also test Godot imported data and live poses",
    )
    args = parser.parse_args()
    if args.output.resolve().is_relative_to(ROOT) or (
        args.output.exists() and any(args.output.iterdir())
    ):
        parser.error("Specify a new, empty directory outside the Godot project")
    if args.roles:
        if len(args.roles) != len(set(args.roles)):
            parser.error("Repeated role")
        if not args.audit and "sit" in args.roles and "person" not in args.roles:
            parser.error("Fit person and sit together")
    if args.frames < 0 or args.engine and (args.frames < 2 or not args.audit):
        parser.error(
            "The live readback uses --audit --frames N with at least two samples"
        )
    cv2.setNumThreads(1)
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        if not args.audit:
            prepare_raster(work)
        run(args, work)


if __name__ == "__main__":
    main()
