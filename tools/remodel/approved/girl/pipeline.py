"""Build the R05 girl from the lower row of the approved two-student PNG."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
from urllib.request import urlretrieve

from items import ITEMS, TEMPLATE_COMMIT
from prepare import prepare

HERE = Path(__file__).resolve().parent
TOOLS = HERE.parent
ROOT = TOOLS.parents[2]
BOY = TOOLS / "boy"

STEPS = ("outlines", "register", "facelm", "template_face", "face_hits", "step1_face", "step2_body",
         "step3a", "step3b", "smooth_step", "step3c", "step4", "acc_tex", "export_girl", "validate")


def checked(path, digest):
    if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError(f"Unexpected template or landmark model: {path}")
    return str(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path, help="Original R05-班级同学.png")
    parser.add_argument("--template", type=Path)
    parser.add_argument("--work", type=Path, default=ROOT / "build/approved/girl")
    parser.add_argument("--model", type=Path, help="Cached MediaPipe face_landmarker.task")
    parser.add_argument("--start", choices=STEPS, default=STEPS[0])
    parser.add_argument("--stop", choices=STEPS, default=STEPS[-1])
    args = parser.parse_args()
    work = args.work.resolve()
    work.mkdir(parents=True, exist_ok=True)
    sys.path.insert(1, str(TOOLS))
    from build import FACE_MODEL_SHA, FACE_MODEL_URL

    model = (args.model or work / "face_landmarker.task").resolve()
    if not model.is_file() and not args.model:
        urlretrieve(FACE_MODEL_URL, model)
    template = (args.template or work / "template.glb").resolve()
    if not args.template:
        template.write_bytes(subprocess.check_output(
            ["git", "show", TEMPLATE_COMMIT + ":assets/characters/class_girl.glb"], cwd=ROOT))
    prepare(args.image, work)
    lib = work / "_fast.so"
    subprocess.run([os.getenv("CC", "cc"), "-O3", "-fPIC", "-shared", str(BOY / "r05_fit.c"),
                    "-o", str(lib), "-lm"], check=True)
    env = dict(os.environ, APPROVED_ITEM="r05", APPROVED_WORK=str(work), APPROVED_RASTER_LIB=str(lib),
               APPROVED_SHEET=str(work / "R05.png"),
               APPROVED_TEMPLATE=checked(template, ITEMS["r05"]["template_sha"]),
               APPROVED_FACE_MODEL=checked(model, FACE_MODEL_SHA), OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1",
               PYTHONPATH=os.pathsep.join([str(HERE), str(BOY), str(TOOLS), os.getenv("PYTHONPATH", "")]))
    for step in STEPS[STEPS.index(args.start):STEPS.index(args.stop)+1]:
        if step == "step3a":
            # The shoes are placed to the measured soles. Hands move with their cuffs.
            # The optional rigid fit of bare arms and shoes is unused by the long sleeves.
            shutil.copyfile(work / "step2_body.npz", work / "step2c.npz")
        print(f"R05 girl · {step}", flush=True)
        subprocess.run([sys.executable, "-m", step], cwd=work, env=env, check=True)


if __name__ == "__main__":
    main()
