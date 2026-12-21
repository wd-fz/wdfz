"""R01–03. Verify rig edits from the original body and unmodified animation tracks."""

import numpy as np
from finish_mesh import unit
from meshutil import adjacency, vertex_normals, weld
from scipy.sparse.csgraph import connected_components

from . import posture, waist
from .xu_action import pending


def panels(ref, expected, delivered, role):
    """Only replace a comparison panel after checking the entire original topology.

    The original folded armpits and inside trouser seam overlap themselves.
    In those folds a triangle can face into the garment in the original.
    Require the corrected triangle to face with its actual neighbours,
    preserve its area and match the replayed panel, including every UV split.
    """
    v, t, b = weld(ref["POSITION"].astype(float) * 1e3, ref["indices"], 0.001)
    _, g = connected_components(adjacency(t, len(v)))
    for count in (3485, 4910):
        sel = np.bincount(g)[g] == count
        if sel.sum() != count:
            raise ValueError("uniform panel changed")
        use = sel[b]
        q = np.zeros_like(v)
        q[b[use]] = expected["POSITION"][use].astype(float) * 1e3
        faces = t[sel[t].all(1)]

        # Use the same seam split for geometric normals on the old and new meshes.
        def normal(points):
            a, b, c = points[faces].transpose(1, 0, 2)
            return np.cross(b - a, c - a)

        n = normal(q)
        n0 = normal(v)
        local = vertex_normals(q, faces)[faces].mean(axis=1)
        if np.min((unit(n) * local).sum(axis=1)) < 0.23:
            raise ValueError("turned into the cloth")
        if np.any(np.linalg.norm(n, axis=1) < 0.16 * np.linalg.norm(n0, axis=1)):
            raise ValueError("collapsed uniform panel")
        changed = (n * n0).sum(1) <= 0
        x, y, z = v[faces].mean(1).T
        if count == 3485:
            zone = (abs(x) < 8) & (y > 777) & (y < 802) & (abs(z) < 69)
            number = 32
        else:
            zone = (abs(x) > 105) & (abs(x) < 168) & (y > 1243) & (y < 1291) & (abs(z) < 75)
            number = 86 if role == "lin" else 102
        if changed.sum() != number or np.any(changed & ~zone):
            raise ValueError(f"{role} unplanned change to a fold")
        if not np.array_equal(delivered["POSITION"][use], expected["POSITION"][use]):
            raise ValueError("uniform position replay")
        ref["POSITION"][use] = expected["POSITION"][use]


def replay(ref, model, out, role):
    posture.hands(model, role)
    posture.fit(model, role)
    # The palm, wrist and elbow pass must reproduce every UV-split vertex.
    p = model.by_name("Skin")
    v, t, b = weld(p["POSITION"].astype(float) * 1e3, p["indices"], 0.001)
    _, g = connected_components(adjacency(t, len(v)))
    count = 2049 if role == "qiao" else 1689
    arms = np.bincount(g)[g] == count
    if arms.sum() != 2 * count:
        raise ValueError("missing hand chart")
    for name in ("POSITION", "NORMAL", "TANGENT"):
        if name in p and not np.array_equal(p[name][arms[b]], out.by_name("Skin")[name][arms[b]]):
            raise ValueError(f"{role} wrist replay failed on {name}")
    suit = waist.cutline(role)
    if role != "qiao":
        panels(ref.by_name(suit), model.by_name(suit), out.by_name(suit), role)
    for name in ("Skin", suit):
        p = model.by_name(name)
        w = p["WEIGHTS_0"]
        if (
            w.min() < 0
            or not np.allclose(w.sum(axis=1), 1.0, rtol=0.0, atol=1e-6)
            or p["JOINTS_0"].max() >= len(model.doc["skins"][0]["joints"])
        ):
            raise ValueError(f"{role} invalid binding on {name}")
        for key in ("JOINTS_0", "WEIGHTS_0"):
            ref.by_name(name)[key][:] = p[key]
    for clip in model.doc["animations"]:
        for sampler in clip["samplers"]:
            index = sampler["output"]
            ref.stream(index, pending(model, index))
