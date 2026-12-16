"""Blender stage for the teacher's expression, frames, dishevelled hair and chalk dust."""

import sys
from pathlib import Path

import numpy as np


def portrait(work):
    from hollow import unwrap
    from meshutil import vertex_normals
    from portrait.sculpt import occlusion
    from pupils.shape import bvh, improve, self_hits

    from tutor import bite, flakes, hair, skull, snarl, specs

    d = np.load(work / "head.npz")
    v, t, n = snarl.carve(d["v"], d["t"])
    v = skull.refine(v, t, n)
    v = skull.turn(v)
    if len(self_hits(v, t)):
        raise ValueError("X04 facial fold")
    eyes = skull.eyes(v, t, d["eyes"], d["f"])
    jaw, jf = bite.teeth(v, t)
    specks, sf, su = flakes.scatter(v, t)
    # Separate the tight bevels before deriving normals. Leave the socket
    # clearance and the attachment points of each patch intact.
    jaw = improve(jaw, jf, jaw.copy(), 0.21)
    specks = improve(specks, sf, specks.copy(), 0.21)
    bands, lenses = specs.groups()
    wire = specs.join(bands)
    lens = specs.join(lenses)
    guards = bvh(v, t)
    for q, f in [(jaw, jf), (specks, sf), (eyes, d["f"]), wire, lens]:
        if guards.overlap(bvh(q, f)):
            raise ValueError("X04 embedded detail")
    cap = hair.cap(v, t)
    locks = hair.dress(cap, v, t, [wire, lens])
    q, f, uv, norm, ring = unwrap.maps(v, t, n)
    # Record contact shadow on the forehead, nose, cheeks and ears.
    # Exclude the transparent lenses and the tiny chalk chips, which are
    # smaller than the spacing of the underlying cheek vertices.
    vertices, tris = specs.join([(q, f), (jaw, jf), wire, cap, *locks])
    normals = vertex_normals(vertices, tris)
    normals[: len(q)] = norm
    ao = occlusion(vertices, tris, normals, False)[: len(q)]
    np.savez(
        work / "visage.npz",
        v=q,
        t=f,
        uv=uv,
        norm=skull.lids(q, f, norm, ring),
        ao=ao,
        ring=ring,
        eyes=eyes,
        teeth=jaw,
        tf=jf,
        **{
            k + str(i): a
            for i, part in enumerate([(specks, sf, su), cap, *locks])
            for k, a in zip("vfu", part)
        },
    )


def cloth(work):
    import bpy
    from hollow import threads
    from portrait.sculpt import occlusion

    with np.load(work / "cloth.npz") as archive:
        d = dict(archive)
    v, t, n = d["v"], d["t"], d["n"]
    mesh = bpy.data.meshes.new("X04 coat and trousers")
    mesh.from_pydata(v.tolist(), [], t.tolist())
    mesh.update()
    if mesh.validate():
        raise ValueError("X04 invalid uniform")
    ao = occlusion(v, t, n, False)
    q, f, pins = threads.fray(d, 0.79)
    np.savez(work / "shade.npz", ao=ao, v=q, t=f, pins=pins)


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    work = Path(sys.argv[-1])
    portrait(work)
    cloth(work)
