"""Blender construction of the two X07 expressions."""

import sys
from pathlib import Path

import numpy as np


def sculpt(work, laughing):
    from echo import coif, shadow, shape, tail
    from hollow import unwrap
    from portrait.sculpt import occlusion
    from pupils.shape import bvh, improve, self_hits
    from tutor import flakes

    from pane import fractures, rain, visage

    s = np.load(work / "head.npz")
    v, t, n = visage.lip_rings(s["v"], s["t"], laughing)
    v = visage.contours(v, t, n, laughing)
    eyes = shape.eyes(v, t, s["eyes"], s["f"])
    chips, f, uv = flakes.scatter(v, t, fractures.FLAKES[:8])
    chips = improve(chips, f, chips.copy(), 0.23)
    blocks = [(v, t), (eyes, s["f"]), (chips, f)]
    extra = {}
    if laughing:
        q, j = visage.teeth(v, t)
        q = improve(q, j, q.copy(), 0.21)
        blocks.append((q, j))
        extra = dict(jaw=q, jf=j)
    for i, (a, b) in enumerate(blocks):
        if len(self_hits(a, b)) or any(bvh(a, b).overlap(bvh(r, g)) for r, g in blocks[:i]):
            raise ValueError(f"X07 embedded feature {i}")
    top = coif.bonnet(v, t)
    v = rain.knot(v)
    top = rain.settle(top)
    locks = rain.pieces(top, v, t, blocks[1:])
    fall = tail.tresses()
    w, h, u, norm, ring = unwrap.maps(v, t, n) if laughing else unwrap.maps(v, t, n, 13, 12)
    normals = shape.shading(w, h, norm, ring)
    ao = occlusion(w, h, norm, False)
    shade = shadow.shade(w, norm, [top, *locks])
    groups = [(chips, f, uv), top, *locks, *fall]
    np.savez(
        work / ("grin.npz" if laughing else "still.npz"),
        v=w,
        t=h,
        u=u,
        n=normals,
        eyes=eyes,
        ao=ao,
        shade=shade,
        ring=ring,
        **extra,
        **{k + str(j): value for j, item in enumerate(groups) for k, value in zip("vfu", item)},
    )


def cloth(work):
    import bpy
    from portrait.sculpt import occlusion

    from pane import pulled

    with np.load(work / "cloth.npz") as raw:
        d = dict(raw)
    v, t, n = d["v"], d["t"], d["n"]
    mesh = bpy.data.meshes.new("X07 ribbed jacket and trainers")
    mesh.from_pydata(v.tolist(), [], t.tolist())
    mesh.update()
    if mesh.validate():
        raise ValueError("X07 garment")
    ao = occlusion(v, t, n, False)
    q, f, pins = pulled.weave(d)
    np.savez(work / "shade.npz", v=q, t=f, pins=pins, ao=ao)


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    work = Path(sys.argv[-1])
    for b in (False, True):
        sculpt(work, b)
    cloth(work)
