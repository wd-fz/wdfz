"""Offline face, clothing and motion fitting on the original R05 schoolgirl rig."""

import numpy as np
from meshutil import vertex_normals
from portrait.landmarks import landmarks
from portrait.sportswear import surface
from scipy.spatial import cKDTree
from sculpt_cast import checked

from . import combing, enamel, girl_rig, girl_uniform, parts, stance, temple, zipper
from .pattern import pattern

GUIDE = "fe021b8d9f7618bf1186c02ca3a5b76c65e91d3445f2bc886125b076d3b9f119"


def fit(actor, work, guides, material):
    from .build import blender

    guide = checked(guides / "class_girl.glb", GUIDE)
    v, _, _, target, good = landmarks(actor, guide)
    pieces = {
        "face": parts.head(actor),
        "eyes": parts.piece(actor, "high-poly"),
        "bite": parts.piece(actor, "teeth_base"),
        "jersey": parts.piece(actor, "R05_Jersey"),
        "outer": parts.piece(actor, "R05_casualsuit", 4910),
        "leaf": parts.piece(actor, "R05_casualsuit", 2016),
    }
    d, j = cKDTree(v).query(pieces["face"][1])
    if np.max(d) > 1.0e-6 or not good[j].all():
        raise ValueError("incomplete correspondence on the schoolgirl's head")
    job = work / (actor.role + ".npz")
    grid = pattern(*pieces["leaf"][1:3], girl=True)
    np.savez(
        job,
        **{k: piece[1] for k, piece in pieces.items()},
        **{k + "_t": piece[2] for k, piece in pieces.items()},
        guide=target[j],
        lgrid=grid,
        jgrid=pieces["jersey"][4].reshape(20, 81),
    )
    blender(job)
    with np.load(job.with_suffix(".finish.npz")) as result:
        for key, (p, _, t, r, b) in pieces.items():
            q = result[key]
            p["POSITION"][r] = q[b] * 0.001
            normals = girl_rig.contour(q, t) if key == "face" else vertex_normals(q, t)
            surface(p, r, normals[b], np.ones(len(b)))
        ao = result["ao"]
    if material:
        from .girl_tone import repaint

        repaint(actor, pieces["face"], ao)
    _, v, _, _, b = pieces["bite"]
    enamel.apply(actor, ao[-len(v) :][b] if material else None)
    from functools import partial

    from portrait import cuffs, grasp, posture

    grasp.palms(actor, actor.role, curl=girl_rig.fingers)
    cuffs.hands(actor, actor.role)
    parts.fingertips(actor)
    posture.fit(actor, actor.role, sleeve=partial(girl_uniform.sleeve, guide=guide))
    girl_uniform.hemline(actor)
    stance.relax(actor)
    girl_rig.neck_bind(actor)
    combing.comb(actor)
    temple.wisps(actor)
    temple.plait(actor)
    original = pieces["leaf"]
    _, v, _, _, b = parts.piece(actor, "R05_casualsuit", 2016)
    lut = np.empty(len(v), int)
    lut[original[4]] = b
    girl_uniform.cords(actor, v[lut[grid]])
    zipper.sew(actor)
    from . import frayed

    frayed.fit_fray(actor)
    frayed.scraps(actor, material)
    if material:
        from .jersey import texture

        texture(actor)
