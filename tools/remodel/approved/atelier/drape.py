"""Blender: wrap the existing torn cloth onto the exterior of the sleeve."""

import sys

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def run(src, dst):
    with np.load(src) as g:
        v, f, p = g["sleeve"], g["faces"], g["patch"]
    pick = (v[f, 0].max(1) < -143) & (v[f, 1].max(1) > 1035) & (v[f, 1].min(1) < 1140)
    region = f[pick]
    bvh = BVHTree.FromPolygons(v.tolist(), region.tolist(), all_triangles=True)
    output = []
    tri = []
    uvw = []
    for anchor in p:
        origin = Vector((-211.0, anchor[1], -16.0 + 0.108 * (anchor[1] - 1087.0)))
        radial = Vector(anchor) - origin
        point, _, _, _ = bvh.ray_cast(origin, radial, 100.0)
        if point is None:
            raise ValueError("R05 sleeve missing")
        height = (Vector(anchor) - point).length
        angle = np.arctan2(-radial.z, -radial.x) + 0.515
        ray = Vector((-np.cos(angle), 0.0, -np.sin(angle)))
        hit, normal, index, _ = bvh.ray_cast(origin, ray, 100.0)
        if hit is None:
            raise ValueError("R05 target missing")
        vertices = region[index]
        a, b, c = v[vertices].astype(float)
        u, w = np.linalg.lstsq(np.column_stack([b - a, c - a]), np.array(hit) - a, rcond=None)[0]
        tri.append(vertices)
        uvw.append([1.0 - u - w, u, w])
        output.append(tuple(hit + ray * (1.85 + height)))
    np.savez(dst, q=output, tri=tri, bary=uvw)


if __name__ == "__main__":
    run(*sys.argv[-2:])
