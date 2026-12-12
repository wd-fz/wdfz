"""Rebuild R05 from the top half of the two-student approval sheet."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from urllib.request import urlretrieve

from PIL import Image

HERE = Path(__file__).resolve().parent
TOOLS = HERE.parent
ROOT = TOOLS.parents[2]
ORIGINAL = "c8423f6d9c1763be2c43481e501ecb2600bfbad51bee2c0457fe8d291d81849e"
TEMPLATE = "3330b8809a37f252f4a6e49a430f2a3e71ede15fb48ff7f964b53f3abb9efcb0"
STEPS = ("trace", "register", "facelm", "template_face", "step1_face", "step2_body",
         "step3a", "step3b", "smooth_step", "step3c", "step4", "acc_tex", "export_glb", "validate")


def checked(path, digest):
    if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError(f"Unexpected asset or template: {path}")
    return str(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path)
    parser.add_argument("--template", type=Path)
    parser.add_argument("--work", type=Path, default=ROOT / "build/approved/boy")
    parser.add_argument("--model", type=Path, help="Cached MediaPipe face_landmarker.task")
    parser.add_argument("--start", choices=STEPS, default=STEPS[0])
    parser.add_argument("--stop", choices=STEPS, default=STEPS[-1])
    args = parser.parse_args()
    work = args.work.resolve()
    work.mkdir(parents=True, exist_ok=True)
    sys.path.insert(1, str(TOOLS))
    from build import FACE_MODEL_SHA, FACE_MODEL_URL
    from items import TEMPLATE_COMMIT, ITEMS
    model = (args.model or work / "face_landmarker.task").resolve()
    if not model.is_file() and not args.model:
        urlretrieve(FACE_MODEL_URL, model)
    template = (args.template or work / "template.glb").resolve()
    if not args.template:
        template.write_bytes(subprocess.check_output(
            ["git", "show", TEMPLATE_COMMIT + ":assets/characters/class_boy.glb"], cwd=ROOT))
    with Image.open(checked(args.image, ORIGINAL)) as source:
        sheet = source.convert("RGB").crop((0, 0, 1536, 512)).resize((3072, 1024), Image.Resampling.LANCZOS)
    sheet.save(work / "R05.png")
    for key, (a, b) in ITEMS["r05"]["panels"].items():
        sheet.crop((a, 0, b + 1, 1024)).save(work / f"panel_{key}.png")
    lib = work / "_fast.so"
    subprocess.run([os.getenv("CC", "cc"), "-O3", "-fPIC", "-shared", str(HERE / "r05_fit.c"),
                    "-o", str(lib), "-lm"], check=True)
    env = dict(os.environ, APPROVED_ITEM="r05", APPROVED_WORK=str(work), APPROVED_RASTER_LIB=str(lib),
               APPROVED_SHEET=str(work / "R05.png"), APPROVED_TEMPLATE=checked(template, TEMPLATE),
               APPROVED_FACE_MODEL=checked(model, FACE_MODEL_SHA), OPENBLAS_NUM_THREADS="1",
               PYTHONPATH=os.pathsep.join([str(HERE), str(TOOLS), os.getenv("PYTHONPATH", "")]))
    for step in STEPS[STEPS.index(args.start):STEPS.index(args.stop)+1]:
        if step == "step1_face":
            # A few raster texels vary by compiler and CPU. Anchor the reviewed expression
            # to the exact template points after verifying the freshly detected face.
            import numpy as np
            anchor = HERE / "anchors.json"
            detected = work / "template_landmarks.json"
            delta = np.subtract(json.loads(anchor.read_text())["pixels"],
                                json.loads(detected.read_text())["pixels"])
            if np.abs(delta).max() > 3:
                raise ValueError("Template face drift exceeds three source pixels")
            shutil.copyfile(anchor, detected)
        if step == "step3a":
            # The sheet specifies the two shoe transforms. Long sleeves keep template hands.
            shutil.copyfile(work / "step2_body.npz", work / "step2c.npz")
        print(f"R05 · {step}", flush=True)
        subprocess.run([sys.executable, "-m", step], cwd=work, env=env, check=True)


if __name__ == "__main__":
    main()
