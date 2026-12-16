import sys
from pathlib import Path

import bpy
import numpy as np
from scipy import sparse


def occlusion(v, t, n):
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
        if pt[1] < 1480 or pt[1] > 1660:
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

    def unit(a):
        return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-12)

    def area(q):
        a, b, c = q[t].transpose(1, 0, 2)
        return np.cross(b - a, c - a)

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
    initial = area(v)
    ref = unit(initial)
    sz = np.linalg.norm(initial, axis=1)
    start = q.copy()
    for step in range(250):
        current = area(q)
        area_old = (ref * current).sum(1)
        bound = np.maximum(sz * 0.25, 0.25 * np.linalg.norm(current, axis=1))
        bad = (sz > 1e-10) & (area_old < bound * 0.999)
        if step == 0:
            print("sculpted", len(v), "vertices, constraining", bad.sum(), "faces")
        if not bad.any():
            break
        faces = t[bad]
        opposite = q[faces[:, [1, 2, 0]]] - q[faces[:, [2, 0, 1]]]
        grad = np.cross(opposite, ref[bad, None, :])
        delta = ((bound[bad] * 1.02 - area_old[bad]) / np.maximum(1e-15, (grad * grad).sum((1, 2))))[
            :, None, None
        ] * grad
        offset = np.zeros_like(q)
        np.add.at(offset, faces, delta)
        offset /= np.maximum(1, np.bincount(faces.ravel(), minlength=n))[:, None]
        q += offset + 0.25 * (A @ offset)
    else:
        raise ValueError("unable to preserve triangle orientation")
    print("projected after", step, "iterations, peak correction", np.linalg.norm(q - start, axis=1).max())
    vn = normals(q)
    for _ in range(3):
        vn += 0.4 * mask[:, None] * (A @ vn - vn)
    ao = occlusion(q, t, unit(vn))
    for _ in range(2):
        local = A @ ao
        ao = np.minimum(ao, local * 1.42 + 0.022)
        ao = 0.8 * ao + 0.2 * local
    np.savez(source.with_suffix(".finish.npz"), v=q, normal=unit(vn), occlusion=ao)
    bpy.data.meshes.remove(mesh)


if __name__ == "__main__":
    for path in sys.argv[sys.argv.index("--") + 1 :]:
        sculpt(Path(path))
