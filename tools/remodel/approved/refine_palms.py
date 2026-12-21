"""Replay V01 and the contact props from the pinned PR source.

Run 'shape' in a separate worktree, import that stage and render V01 with
WDFZ_CAPTURE_DEFORMATION and WDFZ_NATIVE_CELLS. Then run 'finish' with the
original reference directory and the directory of four PNG/JSON pairs.
Only the resulting GLBs are used in the game.
"""

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import cv2
import numpy as np
from atelier.audit import original, validate
from fidelity.assets import Asset
from fidelity.equipment import close_tools, field_rain, field_tools
from fidelity.packing import compact
from fidelity.palm_mask import vmask
from fidelity.streams import share
from pixel_review import references
from refine_turnarounds import BASE
from review_turnarounds import png, windows
from rotation_fit import budget_save
from sculpt_cast import prepare_raster

HANDS = Path("assets/campus/hands/approved")
ROLES = ("lin", "shen", "qiao", "xu")


def shape(work, dst):
    prepare_raster(work)
    from fidelity.palms import cut, piping

    for role in ROLES:
        for side in "LR":
            rel = HANDS / (role + "_" + side + ".glb")
            src = original(BASE, rel, work)
            out = dst / rel
            model = Asset(src)
            cut(model)
            piping(model)
            budget_save(model, out)
            compact(Asset(out), out, src)
            validate(src, out)
    for rel, build in [
        (HANDS / "gesture_objects.glb", close_tools),
        (HANDS.parent / "gesture_objects.glb", field_rain),
        (HANDS.parent.parent / "props/school_objects.glb", field_tools),
    ]:
        src = original(BASE, rel, work)
        model = Asset(src)
        build(model)
        budget_save(model, dst / rel)
        share(dst / rel)
        validate(src, dst / rel)


def finish(work, dst, guides, frames):
    prepare_raster(work)
    from fidelity.wrist import apply, colours

    sources = references(guides)
    for name, key, rect, _ in windows():
        if name != "V01":
            continue
        x, y, w, h = rect
        target = png(sources[name])[y:h, x:w].copy()
        pose = json.loads((frames / (key + ".json")).read_text())
        role = pose["role"]
        (side,) = pose["sides"]
        if role not in ROLES or side not in ("L", "R"):
            raise ValueError(key)
        a = Asset(dst / HANDS / (role + "_" + side + ".glb"))
        diffs = colours(a, frames, target, vmask(key, target))
        # The second hand shares the cuff atlas and inherits the first hand's
        # seam attenuation. The left sports wrist carries an additional watch.
        for s in (side, "L" if side == "R" else "R"):
            rel = HANDS / (role + "_" + s + ".glb")
            src = original(BASE, rel, work)
            out = dst / rel
            model = Asset(out)
            for i, diff in diffs.items():
                if np.abs(diff).max() > 0.3:
                    apply(model, i, diff)
            budget_save(model, out)
            compact(Asset(out), out, src)
            validate(src, out)


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("stage", choices=["shape", "finish"])
    args.add_argument("destination", type=Path)
    args.add_argument("--guides", type=Path)
    args.add_argument("--frames", type=Path)
    opts = args.parse_args()
    cv2.setNumThreads(1)
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        if opts.stage == "shape":
            shape(work, opts.destination)
        else:
            if not opts.guides or not opts.frames:
                args.error("finish needs --frames and --guides")
            finish(work, opts.destination, opts.guides, opts.frames)


if __name__ == "__main__":
    main()
