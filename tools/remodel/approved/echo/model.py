"""Blender builds the same face and hair for both poses of the pupil."""

import sys
from pathlib import Path

import numpy as np


def portrait(work):
    import bpy
    from hollow import unwrap
    from portrait.sculpt import occlusion
    from pupils.shape import bvh, improve, self_hits
    from tutor import flakes

    from echo import coif, fissures, fringe, grimace, shadow, shape, sweep, tail

    s = np.load(work / "head.npz")
    v, t, n = grimace.lips(s["v"], s["t"])
    v = shape.neck(shape.refine(v, t, n), t)
    if len(self_hits(v, t)):
        raise ValueError("X05 face fold")
    eyes = shape.eyes(v, t, s["eyes"], s["f"])
    teeth, jaw = grimace.teeth(v, t)
    teeth = improve(teeth, jaw, teeth.copy(), 0.21)
    a, b, c = flakes.scatter(v, t, fissures.CHIPS)
    chips = improve(a, b, a.copy(), 0.23)
    skin = bvh(v, t)
    for p, f in [(eyes, s["f"]), (teeth, jaw), (chips, b)]:
        if len(self_hits(p, f)) or skin.overlap(bvh(p, f)):
            raise ValueError("X05 embedded facial detail")
    top = coif.bonnet(v, t)
    locks = fringe.sweep_bangs(top, v, t, [(chips, b)])
    loose = sweep.dress(top, v, t, [(chips, b), *locks])
    fall = tail.tresses()
    q, f, uv, norm, ring = unwrap.maps(v, t, n)
    ao = occlusion(q, f, norm, False)
    darkness = shadow.shade(q, norm, [top, *locks, *loose])
    groups = [(chips, b, c), top, *locks, *loose, *fall]
    for idx, (p, g, *_) in enumerate(groups):
        mesh = bpy.data.meshes.new("X05 plasters and locks")
        mesh.from_pydata(p.tolist(), [], g.tolist())
        mesh.update()
        if mesh.validate():
            raise ValueError(f"X05 invalid component {idx}")
        bpy.data.meshes.remove(mesh)
    np.savez(
        work / "visage.npz",
        v=q,
        t=f,
        u=uv,
        n=shape.shading(q, f, norm, ring),
        ring=ring,
        ao=ao,
        shade=darkness,
        eyes=eyes,
        jaw=teeth,
        jf=jaw,
        **{k + str(j): h for j, item in enumerate(groups) for k, h in zip("vfu", item)},
    )


def outfits(work):
    import bpy
    from portrait.sculpt import occlusion

    from echo import pulled

    with np.load(work / "cloth.npz") as blob:
        d = dict(blob)
    for key in ("v", "rest"):
        mesh = bpy.data.meshes.new("X05 uniform " + key)
        mesh.from_pydata(d[key].tolist(), [], d["t"].tolist())
        mesh.update()
        if mesh.validate():
            raise ValueError(f"X05 invalid garment {key}")
        bpy.data.meshes.remove(mesh)
    ao = occlusion(d["v"], d["t"], d["n"], False)
    for key, stool in [("standing", False), ("seated", True)]:
        v, t, pins = pulled.tufts(d, stool)
        np.savez(work / (key + ".npz"), v=v, t=t, pins=pins, ao=ao)


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    work = Path(sys.argv[-1])
    portrait(work)
    outfits(work)
