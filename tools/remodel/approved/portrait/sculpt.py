import sys
from pathlib import Path

import bpy
import numpy as np
from scipy import sparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
from condition import constrain, unit


def occlusion(v, t, n, face_only=True):
    # Cosine-weighted near-field occlusion. The bake lives in the skin atlas,
    # including in compatibility mode, independent of runtime SSAO.
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree

    tree = BVHTree.FromPolygons(v.tolist(), t.tolist(), all_triangles=True)
    count = 96
    k = np.arange(count) + 0.5
    r = np.sqrt(k / count)
    a = k * 2.399963229728653
    rays = [Vector(p) for p in np.c_[r * np.cos(a), r * np.sin(a), np.sqrt(1 - r * r)]]
    result = np.zeros(len(v))
    for i, pt in enumerate(v):
        if face_only and (pt[1] < 1480 or pt[1] > 1660):
            continue
        normal = Vector(n[i])
        origin = Vector(pt) + normal * 0.24
        axis = normal.to_track_quat("Z", "Y")
        s = 0.0
        for direction in rays:
            d = tree.ray_cast(origin, axis @ direction, 28.0)[3]
            if d is not None:
                s += (1.0 - d / 28.0) ** 1.35
        result[i] = s / count
    return result


def sculpt(source):
    job = np.load(source)
    v, t, q, mask = (job[k] for k in ["v", "t", "goal", "soften"])
    mesh = bpy.data.meshes.new(source.stem)
    mesh.from_pydata(v.tolist(), [], t.tolist())
    mesh.update()
    edge = np.empty(len(mesh.edges) * 2, np.int32)
    mesh.edges.foreach_get("vertices", edge)
    i, j = edge.reshape(-1, 2).T
    n = len(v)
    A = sparse.csr_matrix((np.ones(len(i)), (i, j)), (n, n))
    A = A + A.T
    A = sparse.diags(1.0 / np.maximum(A.sum(1).A1, 1)) @ A

    def normals(q):
        mesh.vertices.foreach_set("co", np.ascontiguousarray(q, dtype=np.float32).ravel())
        mesh.update()
        result = np.empty((len(q), 3), np.float32)
        mesh.vertices.foreach_get("normal", result.ravel())
        return result.astype(float)

    vn = normals(q)
    shape = q.copy()
    # Bilateral fairing restricted to malar/temporal planes.
    for _ in range(10):
        shape += 0.45 * (A @ shape - shape)
    shift = np.sum((shape - q) * vn, axis=1, keepdims=True) * vn
    for _ in range(3):
        shift += 0.45 * (A @ shift - shift)
    q += shift * mask[:, None]
    constrain(v, t, q, A)
    extra = {}
    if "lip" in job:
        from self_contact import separate

        separate(v, t, q, float(job["lip"]), lateral=float(job.get("lateral", 0.0)))
    if "xu_face" in job:
        from xu_lips import join

        join(v, t, q)
    if "relax_mouth" in job:
        from commissure import finish

        finish(v, t, q)
    if "shirt_v" in job:
        from drape import fit

        for name in ("shirt", "pants"):
            extra[name] = fit(job, name)
    if "shell_v" in job:
        from self_contact import separate

        old, faces, cap = (job[k] for k in ("shell_v", "shell_t", "shell_q"))
        constrain(old, faces, cap)
        separate(old, faces, cap, 0.0)
        extra["shell"] = cap
    vn = normals(q)
    for _ in range(3):
        vn += 0.4 * mask[:, None] * (A @ vn - vn)
    if "xu_face" in job:
        from commissure import bell, ease

        x, y, z = q.T
        a = abs(x + 4.45)
        wing = (
            ease((-z - 92.0) / 13.0)
            * ease((25.0 - a) / 8.0)
            * ease((y - 1523.0) / 6.0)
            * ease((1552.0 - y) / 11.0)
        )
        wing *= 0.44 + 0.5 * bell(a, 10.1, 5.1)
        lip = ease((-z - 86.0) / 15.0) * bell(a, 19.7, 3.2) * bell(y, 1503.8, 6.0)
        for i in range(5):
            vn += 0.44 * np.maximum(wing, lip)[:, None] * (A @ vn - vn)
        for name in ("eye0", "eye1"):
            old = job[name + "_v"]
            mapped = old.copy()
            separate(old, job[name + "_t"], mapped, 0.0, 36)
            extra[name] = mapped
    if "relax_mouth" in job:
        # Small-radius fairing under the nose tip. Keep the rims of the
        # nostrils and the cupid's bow distinct on the low-density cage.
        from commissure import bell, ease

        x, y, z = q.T
        philtrum = ease((-z - 84.0) / 14.0) * ease((24.0 - abs(x)) / 10.0)
        philtrum *= ease((y - 1535.0) / 5.0) * ease((1555.0 - y) / 6.0)
        philtrum = np.maximum(
            philtrum, 0.82 * bell(x, 0.0, 3.5) * bell(y, 1551.0, 2.0) * ease((-z - 93.0) / 14.0)
        )
        for _ in range(5):
            vn += 0.51 * philtrum[:, None] * (A @ vn - vn)
    ao = occlusion(q, t, unit(vn))
    for _ in range(2):
        local = A @ ao
        ao = np.minimum(ao, local * 1.42 + 0.022)
        ao = 0.8 * ao + 0.2 * local
    np.savez(source.with_suffix(".finish.npz"), v=q, normal=unit(vn), occlusion=ao, **extra)
    bpy.data.meshes.remove(mesh)


if __name__ == "__main__":
    jobs = sys.argv[sys.argv.index("--") + 1 :]
    if jobs[0] == "palms":
        path = Path(jobs[1])
        with np.load(path) as job:
            ao = occlusion(job["v"], job["t"], job["n"], face_only=False)
            np.save(path.with_suffix(".npy"), ao)
    else:
        for path in jobs:
            sculpt(Path(path))
