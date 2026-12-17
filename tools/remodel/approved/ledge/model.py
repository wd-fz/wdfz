"""Blender stage for the lip, eye sockets, flakes and layers of wet hair."""

import sys
from pathlib import Path

import numpy as np


def portrait(work):
    from hollow import unwrap
    from meshutil import vertex_normals, weld
    from portrait.sculpt import occlusion
    from pupils.shape import bvh, self_hits
    from tutor import snarl, specs

    from ledge import dry, face, hair, lips

    src = np.load(work / "head.npz")
    raw, t, n = snarl.carve(src["v"], src["t"], lips.profile)
    v = face.base(raw, t, n)
    eyes = face.eyes(v, t, src["eyes"], src["f"])
    top = hair.cap(v, t)
    specks = list(dry.flakes(v, t))
    detail = [(eyes, src["f"])] + [p[:2] for p in specks]
    locks = hair.dress(top, v, t, detail)
    cap, cf, _ = weld(*top[:2], tol=0.0001)
    pieces = [(v, t), *detail, (cap, cf), *locks]
    blocks = []
    for j, (q, f) in enumerate(pieces):
        test = bvh(q, f)
        if len(self_hits(q, f)) or any(test.overlap(other) for other in blocks):
            raise ValueError(f"X06 head intersection at piece {j}")
        blocks.append(test)
    w, f, u, norm, ring = unwrap.maps(v, t, n)
    # Cast onto the main face before bending the shading into the lower
    # lip. The chips only stand proud by a fraction of a millimetre.
    vertices, tris = specs.join([(w, f), top, *locks])
    normals = vertex_normals(vertices, tris)
    normals[: len(w)] = norm
    ao = occlusion(vertices, tris, normals, False)[: len(w)]
    np.savez(
        work / "visage.npz",
        v=w,
        t=f,
        u=u,
        n=lips.finish(w, f, norm, ring),
        eyes=eyes,
        ring=ring,
        ao=ao,
        **{
            k + str(i): item
            for i, part in enumerate([*specks, top, *locks])
            for k, item in zip("vfun", part)
        },
    )


def cloth(work):
    import bpy
    from portrait.sculpt import occlusion

    from ledge import fray

    with np.load(work / "cloth.npz") as archive:
        d = dict(archive)
    v, t, n = d["v"], d["t"], d["n"]
    mesh = bpy.data.meshes.new("X06 tracksuit, spread grip and trainers")
    mesh.from_pydata(v.tolist(), [], t.tolist())
    mesh.update()
    if mesh.validate():
        raise ValueError("X06 invalid uniform")
    ao = occlusion(v, t, n, False)
    q, f, pins = fray.weave(d)
    np.savez(work / "shade.npz", ao=ao, v=q, t=f, pins=pins)


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    work = Path(sys.argv[-1])
    portrait(work)
    if (work / "cloth.npz").exists():
        cloth(work)
