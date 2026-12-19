"""Blender contact bakes for the corridor apparition."""

import sys
from pathlib import Path

import numpy as np


def portrait(work):
    from meshutil import vertex_normals
    from portrait.sculpt import occlusion
    from pupils.shape import self_hits

    from blank import auricle, crazing, flecks, hair, layout, oval

    v, t = auricle.install(*crazing.plate(*oval.shell()))
    tips, fi = flecks.scatter()
    body = np.vstack([v, tips])
    triangles = np.vstack([t, fi + len(v)])
    if len(self_hits(body, triangles)):
        raise ValueError("X03 chipped surface")
    q, f, uv, norm = layout.maps(v, t)
    shade = occlusion(
        np.vstack([q, tips]),
        np.vstack([f, fi + len(q)]),
        np.vstack([norm, vertex_normals(tips, fi)]),
        False,
    )
    cap = hair.cap(v, t)
    locks = hair.dress(cap, v, t, tips, fi)
    np.savez(
        work / "visage.npz",
        v=q,
        t=f,
        uv=uv,
        norm=norm,
        ao=shade[: len(q)],
        tips=tips,
        fi=fi,
        **{
            key + str(j): k
            for j, d in enumerate([cap, *locks])
            for key, k in zip(["v", "f", "u"], d)
        },
    )


def cloth(work):
    import bpy
    from hollow import threads
    from portrait.sculpt import occlusion

    with np.load(work / "cloth.npz") as archive:
        d = dict(archive)
    v, t, n = d["v"], d["t"], d["n"]
    mesh = bpy.data.meshes.new("X03 cardigan and trousers")
    mesh.from_pydata(v.tolist(), [], t.tolist())
    mesh.update()
    if mesh.validate():
        raise ValueError("X03 invalid uniform")
    ao = occlusion(v, t, n, False)
    q, f, pins = threads.fray(d, 1.59)
    np.savez(work / "shade.npz", ao=ao, v=q, t=f, pins=pins)


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    work = Path(sys.argv[-1])
    portrait(work)
    cloth(work)
