"""V01–08. Fit joint colour and shared objects in the original rig's rest space."""

import argparse
import tempfile
from pathlib import Path

import numpy as np
from atelier.audit import ROOT, original, validate
from atelier.pigment import paint
from finish_mesh import Finish, bell, ease
from relief import pack
from sculpt_cast import prepare_raster

BASE = "99ef11d583533ee6a4ca1cfefbbfb852cff4f27d"
HANDS = Path("assets/campus/hands/approved")

# The long sleeve and the inner cuff share a colour family, but different weaves.
PALETTE = {
    "lin": ((6, 4, 1), (0, -1, 3), (-4, -6, -9)),
    "shen": ((4, 4, 1), (-5, -3, -1), (-4, -3, -4)),
    "qiao": ((-4, -3, -3), (3, -4, -6), (2, -3, -5)),
    "xu": ((1, 1, 0), (6, 6, 5), (-2, -3, 0)),
}


def hand(actor):
    tone, rib, cloth = PALETTE[actor.role.split("_")[0]]
    for part in actor.parts:
        name = part["material"]
        if name not in ("Hand skin", "Natural nail", "Sewn cuff", "School sleeve"):
            continue
        p = part["POSITION"].astype(float) * 1000.0
        x, y, z = p.T
        if name == "Hand skin":
            # Use the actual skin weights instead of a planar stripe. Neighbouring
            # phalanges meet at the folds. The nail, palm and sleeve are distinct.
            joints = part["JOINTS_0"]
            w = part["WEIGHTS_0"]
            fingers = (w * (joints >= 3)).sum(1)
            pads = (w * ((joints >= 5) & (joints % 3 == 2))).sum(1)
            palm = ease((-z - 3) / 17) * bell(y, 51, 41)
            seams = 1.0 - np.square(w).sum(1)
            delta = (fingers * 0.33 + pads * 0.75 + palm)[:, None] * [4, -0.5, -1.3] + tone
            delta -= seams[:, None] * [4, 8, 8]
            delta -= bell(y, -6.0, 10.0)[:, None] * [7, 6, 5]
        elif name == "Natural nail":
            delta = np.tile([3, 4, 2], (len(x), 1))
        else:
            depth = ease((-y - 51.0) / 63.0)
            delta = np.tile(rib if name == "Sewn cuff" else cloth, (len(x), 1)).astype(float)
            delta -= bell(y, -37, 19)[:, None] * [5, 6, 7]
            delta += depth[:, None] * [1, 1, 2]
        paint(actor, part, delta.astype(np.float32))


def articles(actor):
    # One correction per shared UV atlas, including open and closed variants.
    tints = {
        "Anodized": (-8, -8, -7),
        "Knurl": (3, 4, 5),
        "Gore": (-7, -8, -7),
        "Crook": (-4, -5, -5),
        "Bezel": (-3, -3, -4),
        "LCD": (7, 6, -5),
        "Map": (-6, -7, -8),
        "Brushed": (7, 9, 12),
        "Lid": (-5, -6, -6),
        "Swivel": (-8, -7, -6),
        "HDPE": (-6, -6, -5),
        "Tablet": (6, 4, 1),
        "Biscuit": (-5, -8, -11),
        "Foil": (-5, -4, -3),
        "Canvas": (-8, -9, -10),
        "Web": (-4, -4, -5),
        "Linen": (2, 1, -3),
        "Sachet": (2, 1, -2),
        "Plasters": (4, 1, -3),
        "Chalk": (1, 0, -3),
        "Card": (9, 9, 7),
    }
    for p in actor.parts:
        kind = p["material"][4:]
        slot = actor.source(p)
        if (
            kind not in tints
            or slot is None
            or actor.doc["images"][slot]["bufferView"] in actor.changes
        ):
            continue
        xyz = p["POSITION"] * 1000.0
        delta = np.tile(tints[kind], (len(xyz), 1)).astype(np.float32)
        if kind in ("Anodized", "Knurl"):
            # Grip groove, head rim and tail ring.
            along = xyz[:, np.argmax(np.ptp(xyz, axis=0))]
            edge = np.minimum(along - along.min(), along.max() - along)
            delta += bell(edge, 1.9, 1.3)[:, None] * [7, 8, 9]
        paint(actor, p, delta)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as directory:
        work = Path(directory)
        prepare_raster(work)
        for path in sorted((ROOT / HANDS).glob("*.glb")):
            src = original(BASE, HANDS / path.name, work)
            actor = Finish(src)
            (articles if path.stem == "gesture_objects" else hand)(actor)
            dest = (args.output or work) / path.name
            pack(actor.g, dest, actor.changes)
            validate(src, dest)
            if not args.output and dest.read_bytes() != path.read_bytes():
                raise ValueError(f"{path.name} failed replay")


if __name__ == "__main__":
    main()
