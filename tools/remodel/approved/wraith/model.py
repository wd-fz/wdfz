"""Blender worker for sockets, gauze, loose thread placement and contact shade."""

import sys
from pathlib import Path

import numpy as np


def visage(work):
    from portrait.sculpt import occlusion
    from pupils.shape import self_hits

    from wraith import chart, fray, linen, locks, oral, scalp, skull, veins

    d = np.load(work / "head.npz")
    v, t, sel = oral.mouth(d["v"], d["t"])
    v = skull.pose(v, t)
    if len(self_hits(v, t)):
        raise ValueError("crossed mouth")
    eyes = skull.lenses(v, t, d["eyes"], d["f"])
    e, ef = oral.sockets(v, t)
    r = linen.taut(linen.envelope(v, t))
    panels = [linen.panel(r, j) for j in range(4)] + [linen.shred(r, j) for j in range(2)]
    q, f, uv, norm, skin = chart.maps(v, t, sum(sel), panels)
    ao = occlusion(q, f, norm, False)
    line = veins.lines(v, t, panels)
    stuff = fray.fringe(v, t, panels)
    top = scalp.undercut(v, t)
    h = locks.dress(top, panels[:4], v, t)
    np.savez(
        work / "portrait.npz",
        v=q,
        t=f,
        uv=uv,
        norm=norm,
        ao=ao,
        skin=skin,
        eyes=eyes,
        enamel=e,
        ef=ef,
        **{
            a + str(i): arr
            for i, part in enumerate([line, stuff, top, *h])
            for a, arr in zip(("v", "t", "uv"), part)
        },
    )


def cloth(work):
    import bpy
    from portrait.sculpt import occlusion

    from wraith import warp

    d = dict(np.load(work / "cloth.npz"))
    v, t, n = d["v"], d["t"], d["n"]
    mesh = bpy.data.meshes.new("X01 tailored silhouette")
    mesh.from_pydata(v.tolist(), [], t.tolist())
    mesh.update()
    if mesh.validate():
        raise ValueError("damaged cloth")
    ao = occlusion(v, t, n, False)
    q, f, i = warp.strands(d)
    np.savez(work / "shade.npz", ao=ao, v=q, t=f, pins=i)


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    path = Path(sys.argv[-1])
    visage(path)
    cloth(path)
