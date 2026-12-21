"""Fit shoulders, rolling lapels, head and hair in the local meshes of X01–06."""

from pathlib import Path

import numpy as np
from finish_mesh import bell, ease

from .core import band, ids, reshape

FIGURES = Path("assets/campus/figures/otherworld/approved")
# First head surface, shoulder level, lift, lateral extension and falloff.
FORM = {
    "patroller": (8, 1494, 30.0, 11.0, 74.0),
    "roam": (5, 1496, 13.0, 2.0, 78.0),
    "corridor": (5, 1460, 18.0, 7.0, 76.0),
    "teacher": (5, 1425, 37.0, 16.0, 86.0),
    "person": (4, 1344, 16.0, 8.0, 71.0),
    "sit": (4, 964, 12.0, 6.0, 60.0),
    "perimeter": (4, 1446, 25.0, 8.0, 69.0),
}


def lapel(v, role):
    # The first/last sections stay attached to the original seams.
    # Crown the middle of the roll, double back the outer edge.
    if role == "patroller":
        offsets, rows, cols, depth = (9020, 9360), 20, 17, 6.3
    else:
        offsets, rows, cols, depth = (8767, 8907), 14, 10, 6.8
    u, r = np.mgrid[0.0 : 1.0 : complex(rows), 0.0 : 1.0 : complex(cols)]
    span = np.sin(u * np.pi) ** 0.76
    for offset in offsets:
        q = v[offset : offset + rows * cols].reshape(rows, cols, 3)
        edge = ease((r - 0.73) / 0.27)
        q[:, :, 2] -= (
            depth
            * span
            * (
                np.sin(r * np.pi) * 0.92
                + 0.42 * bell(r, 0.77, 0.2)
                + (0.38 if role == "roam" else -0.08) * edge
            )
        )
        q[:, :, 0] -= np.sign(q[:, :, 0]) * span * edge * 1.7
        q[:, :, 1] += span * np.sin(r * np.pi) * 2.2


def coat(p, role, i):
    _, height, dy, dx, spread = FORM[role]
    v = p["POSITION"].astype(float) * 1000.0
    x, y, z = v.copy().T
    side = ease((abs(x) - 58.0) / 88.0)
    shoulder = bell(y, height, spread) * side
    if role == "person":
        # The trailing sleeve seam collapses when the elbow folds during drill.
        shoulder *= 1.0 - ease((z + 24.0) / 50.0) * ease((abs(x) - 106.0) / 53.0)
        # Preserve the skinned shoulder cap where the upper arm folds back
        # across the torso midway through the drill.
        shoulder *= 1.0 - ease((abs(x) - 102.0) / 46.0) * ease((y - 1270.0) / 55.0)
    side_bias = (
        0.70 + 0.30 * ease((-x + 28.0) / 65.0)
        if role in ("teacher", "roam", "person", "corridor", "sit")
        else 1.0
    )
    v[:, 1] += dy * shoulder * side_bias
    v[:, 0] += np.sign(x) * dx * shoulder * side_bias
    if role in ("teacher", "corridor", "person"):
        v[:, 2] += np.tanh(z / 60.0) * shoulder * 3.4
    if role in ("roam", "patroller") and i == 1:
        lapel(v, role)
    if role == "roam" and i == 1:
        g = ids(p)
        mask = np.bincount(g)[g] == 900
        fold = ease((y - 146.0) / 227.0) * ease((877.0 - y) / 234.0)
        v[:, 0] += mask * np.sign(x) * fold * ease((149.0 - abs(x)) / 107.0) * 18.0
    if role == "corridor":
        inset = (
            band(y, 1412.0, 1542.0, 42.0) * ease((110.0 - abs(x)) / 45.0) * ease((-z - 75.0) / 30.0)
        )
        v[:, 0] -= inset * x * 0.046
    if not np.allclose(v, p["POSITION"] * 1000.0, atol=1.0e-5, rtol=0.0):
        reshape(p, v)


def face(p, role, i, pattern):
    if role not in ("person", "sit", "roam", "teacher", "corridor", "perimeter"):
        return
    if role in ("person", "sit") and i == 10:
        return
    if pattern is not None:
        for k in ("POSITION", "NORMAL", "TANGENT"):
            if k in p:
                p[k][:] = pattern[k]
    v = p["POSITION"].astype(float) * 1000.0
    x, y, z = v.copy().T
    if role == "corridor":
        # Retain the larger head above the jaw, ease it off before the
        # neck so the collar still clears the tracking arc.
        v *= 1.0 + 0.075 * ease((y + 70.0) / 62.0)[:, None]
    elif role == "teacher":
        inset = ease((-y - 20.0) / 50.0)
        v[:, 0] -= 0.078 * inset * x
        v[:, 2] -= 0.078 * inset * (z + 10.0)
        if i in (9, 10):
            # Lower the bridge and the lenses together. Keep the temple
            # shoes stationary at the ear, away from the hairline.
            fall = ease((-z - 31.0) / 85.0)
            v[:, 1] -= fall * 8.2
            v[:, 2] -= fall * (8.5 + 4.4 * bell(x, 0.0, 20.0))
    elif role == "roam":
        # A common field keeps the roots and underlying cap on the skull.
        h = ease((abs(x) - 56.0) / 50.0) * ease((155.0 - y) / 81.0) * ease((y + 18.0) / 60.0)
        v[:, 0] -= x * 0.035 * h
        v[:, 1] -= 3.6 * h
    elif role == "perimeter":
        chin = ease((85.0 - y) / 40.0) * ease((y + 60.0) / 31.0)
        v[:, 1] += (85.0 - y) * 0.064 * chin
        lock = ease((-z - 27.0) / 105.0) * ease((y - 76.0) / 115.0)
        v[:, 1] -= 6.5 * lock
        v[:, 2] -= 2.2 * lock
    elif role in ("person", "sit"):
        # Affine shear towards the forehead, taper to leave the elastic
        # and the anchored ponytail unchanged behind the head.
        tip = ease((-z + 30.0) / 168.0)
        v[:, 1] -= (y - 10.0) * 0.065 * tip
        v[:, 0] -= (z + 78.0) * 0.021 * tip
        v[:, 2] -= 1.15 * tip
    reshape(p, v)


def shade(actor, i):
    # Some hands and heads use the same material name but different
    # texture slots. Select the actual primitive, never the other UV set.
    from portrait.garment import bake

    role = actor.role
    p = actor.parts[i]
    mat = p["material"]
    head = i == FORM[role][0]

    def paint(coords, source, normal):
        x, y, z = coords[:, :3].T
        if head:
            if role == "corridor":
                edge = ease((-y - 39.0) / 61.0)
                return source * (1.0 - 0.39 * edge[:, None])
            return source
        if role in ("person", "sit"):
            # The pale yoke is a woven band; use the shoulder height to
            # roll its brightness down on the outer half of the sleeve.
            top = FORM[role][1]
            fade = ease((y - top + 202.0) / 162.0) * ease((abs(x) - 36.0) / 80.0)
            return source * (1.0 - 0.16 * (fade * ease((source.mean(1) - 79.0) / 69.0))[:, None])
        if role == "corridor":
            collar = ease((y - 1332.0) / 115.0) * ease((145.0 - abs(x)) / 53.0)
            white = ease((source.mean(1) - 58.0) / 58.0)
            return source * (1.0 - 0.30 * (white * collar)[:, None])
        if role in ("patroller", "roam"):
            h = band(y, 1220.0, 1530.0, 82.0) * ease((-z - 76.0) / 45.0)
            ridge = 0.17 * bell(abs(x), 67.0 + (y - 1370.0) * 0.21, 17.0) - 0.067
            return source * (1.0 + (h * ridge)[:, None])
        return source

    prior = actor.mats[mat]
    actor.mats[mat] = actor.doc["materials"][actor.specs[i]["material"]]
    try:
        bake(actor, p, np.empty((len(p["POSITION"]), 0)), paint)
    finally:
        actor.mats[mat] = prior


def fit(actor, reference):
    role = actor.role
    split = FORM[role][0]
    for i, p in enumerate(actor.parts):
        if i < split:
            coat(p, role, i)
        else:
            face(p, role, i, reference.parts[i] if reference else None)
    if role in ("patroller", "roam", "person", "sit"):
        shade(actor, 1)
    if role == "corridor":
        shade(actor, 0)
        shade(actor, split)
