"""Adjust R02's folded lapels and sweep the light piping along the skinned edge.

Input is the untrimmed R02 after relief.py. Keep the original cloth atlas and
reuse the binding of each hem vertex, including where the atlas splits a seam.
"""
import argparse
from pathlib import Path

import numpy as np

from glbio import Glb
from meshutil import vertex_normals
from relief import pack


def unit(p):
    return p / np.maximum(np.linalg.norm(p, axis=-1, keepdims=True), 1e-10)


def finish(source, output):
    g = Glb(source)
    doc = g.doc
    mesh = doc["meshes"][0]
    if any(m["name"] == "R02_Piping" for m in doc["materials"]):
        raise ValueError("Already trimmed")
    cloth = next(p for p in mesh["primitives"] if doc["materials"][p["material"]]["name"] == "R02_casualsuit")
    attr = cloth["attributes"]
    p = g.accessor(attr["POSITION"]).copy()
    # parts.fall_collar: 72 columns, 14 rows on each side, then 2 rims and caps.
    tri = g.accessor(cloth["indices"]).ravel().reshape(-1, 3)[-4028:]
    ids = np.unique(tri)
    _, weld = np.unique(p[ids], axis=0, return_inverse=True)
    weld = weld.ravel()
    assert weld.max() + 1 == 2016 and p[ids, 1].min() > 1.38
    rim = tri[3834:3976:2]
    edge = np.r_[rim[0, 2], rim[:, 0]]
    assert np.allclose(p[rim[1:, 2]], p[rim[:-1, 0]])
    x, y, z = p[ids].T
    # Turn the two front ends down towards the zipper, leaving the back of
    # the collar and the area under the chin in place.
    front = np.clip((-z-.018)/.057, 0, 1)
    fall = front * np.clip((1.447-y)/.043, 0, 1)
    mid = np.exp(-((x+.006)/.040)**2)
    p[ids, 1] -= fall * (.019 * mid - .003)
    p[ids, 2] -= fall * (.009 + .011 * mid)
    p[ids, 0] += fall * np.where(x < -.006, .010, -.004) * mid
    # Lift the left lapel clear of the canvas strap across the shoulder.
    band = np.clip((x-.018)/.034, 0, 1)*np.clip((.015-z)/.045, 0, 1)
    p[ids, 2] -= 0.019 * band * np.clip((1.470-y)/.052, 0, 1)
    pos = np.empty((2016, 3))
    pos[weld] = p[ids]
    t = weld[np.searchsorted(ids, tri)]
    n = g.accessor(attr["NORMAL"]).copy()
    n[ids] = vertex_normals(pos, t)[weld]
    tangent = g.accessor(attr["TANGENT"]).copy()
    u = tangent[ids, :3]
    tangent[ids, :3] = unit(u - (u*n[ids]).sum(axis=1, keepdims=True)*n[ids])
    changes = {}
    for key, data in (("POSITION", p), ("NORMAL", n), ("TANGENT", tangent)):
        acc = doc["accessors"][attr[key]]
        view = acc["bufferView"]
        assert acc.get("byteOffset", 0) == 0 and doc["bufferViews"][view]["byteLength"] == data.nbytes
        changes[view] = data.tobytes()
        if key == "POSITION":
            acc.update(min=data.min(0).tolist(), max=data.max(0).tolist())

    def append(data, kind, integer=False):
        data = np.ascontiguousarray(data, dtype="<u2" if integer else "<f4")
        view = len(doc["bufferViews"])
        changes[view] = data.tobytes()
        doc["bufferViews"].append({"buffer": 0, "byteLength": data.nbytes})
        acc = dict(bufferView=view, count=len(data), componentType=5123 if integer else 5126, type=kind)
        if kind == "VEC3":
            acc.update(min=data.min(0).tolist(), max=data.max(0).tolist())
        doc["accessors"].append(acc)
        return len(doc["accessors"])-1

    center = p[edge] * .42 + p[np.r_[tri[3835, 1], rim[:, 1]]] * .58
    tangent = unit(np.gradient(center, axis=0))
    side = unit(np.cross(tangent, [0, 1, 0]))
    up = np.cross(side, tangent)
    angles = np.arange(8) * (np.pi/4)
    normal = (np.cos(angles)[None, :, None]*side[:, None] + np.sin(angles)[None, :, None]*up[:, None])
    vertices = center[:, None] + .00175*normal
    faces = []
    for j in range(71):
        for i in range(8):
            a, b = j*8+i, j*8+(i+1)%8
            faces.extend([(a, a+8, b), (b, a+8, b+8)])
    for j in range(1, 7):
        faces.extend([(0, j, j+1), (568, 569+j, 568+j)])
    # Use the same skin streams as the folded edge, without adding a joint.
    mat = len(doc["materials"])
    doc["materials"].append(dict(name="R02_Piping", doubleSided=True, pbrMetallicRoughness=dict(
        baseColorFactor=[.43, .44, .40, 1.], metallicFactor=0., roughnessFactor=.86)))
    attrs = {"POSITION": append(vertices.reshape(-1, 3), "VEC3"), "NORMAL": append(normal.reshape(-1, 3), "VEC3")}
    for key in ("JOINTS_0", "WEIGHTS_0"):
        attrs[key] = append(g.accessor(attr[key])[edge].repeat(8, axis=0), "VEC4", key == "JOINTS_0")
    mesh["primitives"].append(dict(attributes=attrs, indices=append(np.ravel(faces), "SCALAR", True), material=mat))
    pack(g, output, changes)


def verify_clearance(model):
    # Same sampled skinning and BVH distance as the shoulder braid.
    from girl.braid_check import Surface, Rig, fcl

    g = Glb(model)
    rig = Rig(g)
    parts = {p["material"]: p for p in g.primitives()}
    collar = dict(parts["R02_casualsuit"])
    collar["indices"] = collar["indices"][-4028:]
    strap = Surface(parts["R02Strap"], lambda p: p[:, 1] > 1.20)
    trim = [Surface(mesh, lambda p: np.ones(len(p), dtype=bool)) for mesh in (collar, parts["R02_Piping"])]
    closest = np.full(2, np.inf)
    samples = 0
    for clip in g.doc["animations"]:
        for u in np.linspace(0, 1, 24, endpoint=False):
            m = rig.pose(clip, u)
            shoulder = strap.posed(m)
            closest = np.minimum(closest, [fcl.distance(shoulder, item.posed(m)) for item in trim])
            samples += 1
    print(samples, "poses, minimum gaps (mm):", (1000*closest).round(3))
    if samples == 0 or not np.all(np.isfinite(closest) & (closest > 0)):
        raise ValueError("Lapels or piping intersect the strap")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    finish(args.source, args.output)
    if args.verify:
        verify_clearance(args.output)
