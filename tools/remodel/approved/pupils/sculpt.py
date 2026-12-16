"""Blender entry point. Rebuild R05 in bind space and validate the delivered loops."""

import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from meshutil import vertex_normals
from portrait.sculpt import occlusion

from pupils import boy, collar, eyes
from pupils.shape import bvh, normal, repair, self_hits, unit


def check(name, v, t, q, minimum):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(q.tolist(), [], t.tolist())
    mesh.update()
    if mesh.validate(verbose=True, clean_customdata=False):
        raise ValueError("invalid Blender mesh " + name)
    area = np.empty(len(t), np.float32)
    mesh.polygons.foreach_get("area", area)
    bpy.data.meshes.remove(mesh)
    old = v[t]
    base = np.linalg.norm(np.cross(old[:, 1] - old[:, 0], old[:, 2] - old[:, 0]), axis=1)
    ratio = (2.0 * area / np.maximum(base, 1e-9)).min()
    n = vertex_normals(q, t)
    align = (unit(n[t].mean(1)) * normal(q, t)).sum(1)
    hits = self_hits(q, t)
    print(
        f"{name}: {len(hits)} overlaps, minimum normal cosine {align.min():.3f}, area ratio {ratio:.3f}"
    )
    if len(hits) or (align <= 0.15).any() or ratio < minimum or area.min() < 1e-4:
        raise ValueError("local shape " + name)
    return n


def bake(job):
    with np.load(job) as data:
        v, t = data["face"], data["face_t"]
        w, g = data["cap"], data["cap_t"]
        o, f = data["eye"], data["eye_t"]
        tooth, d = data["bite"], data["bite_t"]
        tail, j = data["rear"], data["rear_t"]
        end, k = data["tip"], data["tip_t"]
        rear = repair(tail, j, tail.copy(), 0.52)
        tip = repair(end, k, end.copy(), 0.52)
        from pupils.shape import delivered, improve

        leaf, s = data["lapel"], data["lapel_t"]
        polo, r = data["under"], data["under_t"]
        face = delivered(improve(v, t, collar.neck(boy.face(v, t), t), 0.245))
        face = delivered(improve(v, t, boy.pad(face, t), 0.243))
        lapel = delivered(collar.lapel(leaf, s))
        under = delivered(collar.collar(polo, r))
        cap = boy.cap(w, g)
        eye = eyes.set_eyes(
            face, t, o, f, [[-29.5, 1577.6, -135.6], [34.2, 1575.7, -134.0]], [0.0, 1.09, 1.6], 11.7
        )
        models = [
            ("face", v, t, face, 0.239),
            ("cap", w, g, cap, 0.21),
            ("eye", o, f, eye, 0.18),
            ("rear", tail, j, rear, 0.49),
            ("tip", end, k, tip, 0.48),
            ("lapel", leaf, s, lapel, 0.38),
            ("under", polo, r, under, 0.1),
            ("bite", tooth, d, tooth, 0.99),
        ]
        coords = []
        tri = []
        normals = []
        for key, src, indices, result, minimum in models:
            tri.append(indices + sum(map(len, coords)))
            coords.append(result)
            normals.append(check(key, src, indices, result, minimum))
        skull = bvh(face, t)
        if skull.overlap(bvh(eye, f)) or skull.overlap(bvh(tooth, d)):
            raise ValueError("lid or lip intersection")
        if (
            skull.overlap(bvh(lapel, s))
            or skull.overlap(bvh(under, r))
            or bvh(lapel, s).overlap(bvh(under, r))
        ):
            raise ValueError("shirt and neck clearance")
        shade = occlusion(np.vstack(coords), np.vstack(tri), np.vstack(normals), face_only=False)
        np.savez(
            job.with_suffix(".finish.npz"),
            face=face,
            cap=cap,
            eye=eye,
            rear=rear,
            tip=tip,
            ao=shade,
            lapel=lapel,
            under=under,
        )


if __name__ == "__main__":
    for path in sys.argv[sys.argv.index("--") + 1 :]:
        bake(Path(path))
