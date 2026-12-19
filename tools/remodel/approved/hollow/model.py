"""Blender stage for clearance, contact shading and the rolled gaze of X02."""

import sys
from pathlib import Path

import numpy as np


def portrait(work):
    from portrait.sculpt import occlusion
    from pupils.shape import self_hits

    from hollow import droplet, enamel, expression, fringe, grimace, unwrap

    d = np.load(work / "head.npz")
    v, t, sel = grimace.carve(d["v"], d["t"])
    v = expression.pose(v, t)
    if len(self_hits(v, t)):
        raise ValueError("X02 folded head")
    eyes = expression.eyes(v, t, d["eyes"], d["f"])
    teeth, tf = enamel.fit(v, t)
    line, lf, lcoords = droplet.beads(v, t)
    q, f, uv, norm, ring = unwrap.maps(v, t, sum(sel))
    ao = occlusion(q, f, norm, False)
    scalp = fringe.cap(v, t)
    locks = fringe.dress(scalp, v, t, [(eyes, d["f"]), (teeth, tf), (line, lf)])
    np.savez(
        work / "visage.npz",
        v=q,
        t=f,
        uv=uv,
        norm=norm,
        ring=ring,
        ao=ao,
        eyes=eyes,
        teeth=teeth,
        tf=tf,
        **{
            key + str(i): arr
            for i, part in enumerate([(line, lf, lcoords), scalp, *locks])
            for key, arr in zip(("v", "f", "u"), part)
        },
    )


def cloth(work):
    import bpy
    from portrait.sculpt import occlusion

    from hollow import threads

    d = dict(np.load(work / "cloth.npz"))
    v, t, n = d["v"], d["t"], d["n"]
    mesh = bpy.data.meshes.new("X02 garment")
    mesh.from_pydata(v.tolist(), [], t.tolist())
    mesh.update()
    if mesh.validate():
        raise ValueError("torn geometry")
    ao = occlusion(v, t, n, False)
    q, f, i = threads.fray(d)
    np.savez(work / "shade.npz", ao=ao, v=q, t=f, pins=i)


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    work = Path(sys.argv[-1])
    portrait(work)
    cloth(work)
