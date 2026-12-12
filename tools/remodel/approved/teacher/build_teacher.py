"""Rebuild the R06 teacher from the approved PNG, using R01–03 and R05 shared stages."""

import argparse
import hashlib
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
from urllib.request import urlretrieve

from config import CONFIG

HERE = Path(__file__).resolve().parent
TOOLS = HERE.parent
ROOT = TOOLS.parents[2]
sys.path.insert(1, str(TOOLS))
from build import FACE_MODEL_SHA, FACE_MODEL_URL  # noqa: E402
from items import TEMPLATE_COMMIT  # noqa: E402

STAGES = (
    "outline",
    "register",
    "facelm",
    "template_face",
    "step1_face",
    "body",
    "step3b",
    "step3c",
    "step4",
    "refine",
    "export_glb",
    "validate",
)


def checked(path, expected):
    path = path.resolve()
    if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise ValueError(f"Unexpected input file: {path}")
    return str(path)


def refresh_parts(transfer=False):
    import pickle
    from sculpt import reshape, bake_details

    with open("step4.pkl", "rb") as stream:
        parts = pickle.load(stream)
    reshape(parts)
    if transfer:
        bake_details(parts)
    return parts


def stage(name):
    # R05 supplies the faster silhouette fit, traced hair masks, template
    # albedo lookup and export hooks. Use the base portrait and bake routines:
    # the boy's measured chin depth, shirt and jacket belong to his sheet.
    from boy import raster

    sys.modules["raster"] = raster
    from boy import fit_body

    sys.modules["fit_body"] = fit_body
    from boy import fit_total, eye_depth, regions

    sys.modules.update(fit_total=fit_total, eye_depth=eye_depth, regions=regions)
    if name == "outline":
        import outline

        outline.masks()
    elif name == "step3b":
        runpy.run_module("boy.step3b", run_name="__main__")
        runpy.run_module("boy.smooth_step", run_name="__main__")
    elif name == "step4":
        runpy.run_module("step4", run_name="__main__")
        shutil.copyfile("tex_skin.png", "skin_base.png")
        shutil.copyfile("tex_cloth.png", "cloth_base.png")
    elif name == "refine":
        import refine

        # Existing R06 bake caches predate the separate shirt pass.
        if not Path("cloth_base.png").exists():
            shutil.copyfile("tex_cloth.png", "cloth_base.png")
        shutil.copyfile("skin_base.png", "tex_skin.png")
        refine.touch_up()
        refresh_parts(transfer=True)
    elif name == "export_glb":
        from boy import export_glb

        sys.modules["export_glb"] = export_glb
        parts = refresh_parts()
        joints = export_glb.joint_positions(parts)
        export_glb.build(parts, joints, "teacher_r06.glb")
    elif name in ("template_face", "step1_face"):
        runpy.run_module("boy." + name, run_name="__main__")
    else:
        runpy.run_module(name, run_name="__main__")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path)
    parser.add_argument("--template", type=Path)
    parser.add_argument("--model", type=Path, help="Cached MediaPipe face_landmarker.task")
    parser.add_argument("--work", type=Path, default=ROOT / "build/approved/teacher")
    parser.add_argument("--start", choices=STAGES, default=STAGES[0])
    parser.add_argument("--stop", choices=STAGES, default=STAGES[-1])
    parser.add_argument("--godot", type=Path, help="Generate comparison sheets with Godot 4.7.2")
    parser.add_argument("--pictures", type=Path)
    args = parser.parse_args()
    work = args.work.resolve()
    work.mkdir(parents=True, exist_ok=True)
    model = args.model or work / "face_landmarker.task"
    if not args.model and not model.is_file():
        urlretrieve(FACE_MODEL_URL, model)
    template = args.template or work / "template.glb"
    if not args.template:
        template.write_bytes(
            subprocess.check_output(
                ["git", "show", TEMPLATE_COMMIT + ":assets/characters/teacher.glb"], cwd=ROOT
            )
        )
    lib = work / "_fast.so"
    subprocess.run(
        [
            os.getenv("CC", "cc"),
            "-O3",
            "-fPIC",
            "-shared",
            str(TOOLS / "boy/r05_fit.c"),
            "-o",
            str(lib),
            "-lm",
        ],
        check=True,
    )
    env = dict(
        os.environ,
        APPROVED_ITEM="r06",
        APPROVED_WORK=str(work),
        APPROVED_TEMPLATE=checked(template, CONFIG["template_sha"]),
        APPROVED_SHEET=checked(args.image, CONFIG["sheet_sha"]),
        APPROVED_FACE_MODEL=checked(model, FACE_MODEL_SHA),
        APPROVED_RASTER_LIB=str(lib),
        OPENBLAS_NUM_THREADS="1",
        OMP_NUM_THREADS="1",
        PYTHONPATH=os.pathsep.join((str(HERE), str(TOOLS), os.getenv("PYTHONPATH", ""))),
    )
    for name in STAGES[STAGES.index(args.start) : STAGES.index(args.stop) + 1]:
        print("R06 ·", name, flush=True)
        cmd = [sys.executable, str(HERE / "build_teacher.py"), "--stage", name]
        if name == "step4" and env.get("APPROVED_BAKE_LOCK"):
            cmd = ["flock", env["APPROVED_BAKE_LOCK"]] + cmd
        subprocess.run(cmd, cwd=work, env=env, check=True)
    if args.godot:
        from review_teacher import capture

        capture(work, env, str(args.godot), args.pictures or work / "pictures")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--stage"]:
        name = sys.argv[2]
        sys.argv = [name]
        stage(name)
    else:
        main()
