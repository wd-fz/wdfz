"""Audit both pupil poses and their positions as imported by Godot."""

import subprocess
from pathlib import Path

import numpy as np
from clearance import Rig
from finish_mesh import Finish
from meshutil import weld
from pupils.shape import normal, unit
from wraith import verify
from wraith.imported import read_capture

from . import build, coif, poise
from .motion import hair_turn

STANDING = verify.Layout(build.MODEL, build.SOURCE, 4, 2)
SITTING = verify.Layout(build.SEAT, build.SEATED, 4, 2)


def attachment(spec):
    return {
        "name": "Ponytail",
        "mesh": 2,
        "translation": poise.elastic(coif.HINGE, build.PIVOT, spec == SITTING).tolist(),
    }


def imported(root, work, frames, spec, source):
    parts, clips = read_capture(root, work, frames, spec)
    transforms = np.fromfile(work / "drape.bin", dtype="f").reshape(6, 4, 3)
    origin = source.doc["nodes"][2 if spec == SITTING else 25]["translation"]
    if spec == SITTING and not np.allclose(transforms[0, 3], origin, atol=0.000001):
        raise ValueError("unmatched seated eye line")
    if not np.allclose(transforms[1:, 3], attachment(spec)["translation"], atol=0.000001):
        raise ValueError("displaced elastic")
    looks = [
        (0.0, 0.0, 0.0),
        (0.055, 1.38, 0.19),
        (-0.13, -1.42, -0.16),
        (-0.28, 0.0, 0.0),
        (0.55, 0.0, 0.0),
    ]
    for tx, look in zip(transforms[1:], looks, strict=True):
        if not np.allclose(tx[:3].T, hair_turn(*look), atol=0.000002):
            raise ValueError(f"failed to drape ponytail at {look}")
    return parts, clips


def sample(parts, clips, anchor, spec, work, frames):
    seated = spec == SITTING
    data = verify.geometry(parts[:10], spec, seated=seated)
    tail = parts[10]
    x = tail["POSITION"].astype(float) * 1e3
    t = tail["indices"].astype(int)
    if np.min((normal(x, t) * unit(tail["NORMAL"][t].mean(1))).sum(1)) <= 0.0:
        raise ValueError("reversed ponytail normal")
    v, t, _ = weld(x, t, tol=0.0002)
    data.update(
        tail=v,
        tail_t=t,
        elastic=poise.elastic(coif.HINGE, build.PIVOT, seated) * 1e3,
        anchor=np.array(anchor) * 1e3,
        seated=seated,
    )
    for name, seq in clips.items():
        soles = np.array([Rig.skin(parts[2], m)[:, 1].min() * 1000.0 for m in seq])
        print(
            f"{spec.actor} {name} {len(soles)} soles {soles.min():.3f} to {soles.max():.3f} mm",
            flush=True,
        )
        if soles.min() < -1.0e-4 or soles.max() > 1.4:
            raise ValueError(f"floor contact {name}")
        data[name] = seq[np.linspace(0, len(seq) - 1, frames).round().astype(int)]
    path = work / "pupil.npz"
    np.savez(path, **data)
    subprocess.run(
        [
            "blender",
            "-b",
            "--factory-startup",
            "-t",
            "3",
            "--python-exit-code",
            "1",
            "-P",
            str(Path(__file__).with_name("motion.py")),
            "--",
            str(path),
        ],
        check=True,
    )


def inspect(old, root, work, frames, spec, engine):
    before = Finish(old / spec.model)
    a = Finish(root / spec.model)
    verify.layout(before, a, spec, attachment(spec))
    seated = spec == SITTING
    anchor = a.doc["nodes"][2 if seated else 25]["translation"]
    seq = {}
    if not seated:
        rig = Rig(a.g)
        for clip in a.doc["animations"]:
            key = clip["name"].removesuffix("_loop")
            m = np.stack([rig.pose(clip, t) for t in np.linspace(0.0, 1.0, max(257, frames))])
            neck = m[:, 4] @ np.linalg.inv(rig.ibm[4].astype(float))
            seq[key] = np.concatenate([m, neck[:, None]], axis=1)
    sample(a.parts, seq, anchor, spec, work, frames)
    if engine:
        parts, clips = imported(root, work, frames, spec, a)
        sample(parts, clips, anchor, spec, work, frames)
    print(
        spec.actor,
        sum(len(p["POSITION"]) for p in a.parts),
        "vertices",
        sum(len(p["indices"]) for p in a.parts),
        "triangles",
        (old / spec.model).stat().st_size,
        "->",
        (root / spec.model).stat().st_size,
        "bytes",
        flush=True,
    )
