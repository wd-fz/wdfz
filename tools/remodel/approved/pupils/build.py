"""Recover the same GLB layouts after a Blender sculpt and material pass."""

import subprocess
from pathlib import Path

import numpy as np
from meshutil import vertex_normals
from portrait.sportswear import surface

from . import groom, parts, piping


def fit(actor, work, *, guides, material=True):
    if actor.role == "class_girl":
        from . import schoolgirl

        return schoolgirl.fit(actor, work, guides, material)
    parts.unfold(actor)
    parts.restore_tip(actor)
    parts.teeth(actor)
    components = {
        "face": parts.head(actor),
        "cap": parts.piece(actor, "Skin", 3164),
        "eye": parts.piece(actor, "high-poly"),
        "rear": parts.piece(actor, "Skin", 97),
        "tip": parts.piece(actor, "Skin", 12),
        "lapel": parts.piece(actor, "R05_casualsuit", 2016),
        "under": parts.piece(actor, "Skin", 100),
        "bite": parts.piece(actor, "teeth_base"),
    }
    job = work / (actor.role + ".npz")
    np.savez(
        job,
        **{k: part[1] for k, part in components.items()},
        **{k + "_t": part[2] for k, part in components.items()},
    )
    blender(job)
    occlusion = np.zeros(len(actor.by_name("Skin")["POSITION"]))
    with np.load(job.with_suffix(".finish.npz")) as result:
        start = 0
        for key in ("face", "cap", "eye", "rear", "tip", "lapel", "under"):
            p, v, t, region, b = components[key]
            q = result[key]
            p["POSITION"][region] = q[b] * 0.001
            surface(p, region, vertex_normals(q, t)[b], np.ones(len(b)))
            if key in ("face", "cap"):
                occlusion[region] = result["ao"][start + b]
            if key in ("lapel", "under"):
                weights = piping.bind(components[key], q)
                if key == "lapel":
                    piping.trim(actor, components[key], q, weights)
            start += len(v)
    groom.apply(actor)
    if material:
        from .atlas import repaint

        repaint(actor, occlusion)

    from portrait import posture

    from . import stance, zipper

    posture.hands(actor, actor.role)
    parts.fingertips(actor)
    posture.fit(actor, actor.role)
    stance.drape(actor)
    stance.relax(actor)
    zipper.sew(actor)
    if material:
        from .jersey import texture

        texture(actor)


def blender(job):
    subprocess.run(
        [
            "blender",
            "--background",
            "--factory-startup",
            "--python-exit-code",
            "1",
            "--python",
            str(Path(__file__).with_name("sculpt.py")),
            "--",
            str(job),
        ],
        check=True,
    )
