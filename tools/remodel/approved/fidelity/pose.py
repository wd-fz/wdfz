"""Project the actual skinned mesh and bone attachments in a Godot audit shot.

The GLTF source has a different instance order from Godot (notably X08).
Use the rig's bind indices and the original instance names, never the order of
the children under Skeleton3D. Triangles and pixel weights remain in source
order throughout the fit.
"""

import json

import numpy as np

from finish_mesh import unit


def transformed(p, instance):
    positions = p["POSITION"].astype(float)
    normals = p["NORMAL"].astype(float)
    if "JOINTS_0" not in p:
        if instance["pose"]:
            raise ValueError("Missing skinned vertex data")
        t = np.asarray(instance["world"])
        return positions @ t[:3] + t[3], unit(normals @ np.linalg.inv(t[:3]).T)
    basis = np.asarray(instance["pose"])
    if not len(basis) or p["JOINTS_0"].max() >= len(basis):
        raise ValueError("Incomplete bind array")
    pose = np.einsum("ij,ijkm->ikm", p["WEIGHTS_0"], basis[p["JOINTS_0"]])
    vertices = np.einsum("ij,ijk->ik", positions, pose[:, :3]) + pose[:, 3]
    # Orthogonal bases plus uniform scale in the source animations.
    posed = unit(np.einsum("ij,ijk->ik", normals, pose[:, :3]))
    return vertices, posed


def points(actor, meshes):
    matched = {m["name"]: m for m in meshes}
    names = {n["mesh"]: n["name"] for n in actor.doc["nodes"] if "mesh" in n}
    if len(matched) != len(meshes):
        raise ValueError("Ambiguous instance")
    vertices = []
    normals = []
    for index, mesh in enumerate(actor.doc["meshes"]):
        inst = matched[names[index]]
        if len(mesh["primitives"]) != inst["surfaces"]:
            raise ValueError("Missing surfaces in " + names[index])
        for _ in mesh["primitives"]:
            p = actor.parts[len(vertices)]
            xyz, n = transformed(p, inst)
            vertices.append(xyz)
            normals.append(n)
    if len(vertices) != len(actor.parts):
        raise ValueError("Unprojected mesh")
    return np.concatenate(vertices), np.concatenate(normals)


def project(actor, path, h, w):
    data = json.loads(path.read_text())
    xyz, n = points(actor, data["meshes"])
    camera = np.asarray(data["camera"])
    local = (xyz - camera[3]) @ camera[:3].T
    uv = local[:, :2] * np.array([h, -h]) / data["size"] + [w * 0.5, h * 0.5]
    return uv, -local[:, 2], (n @ camera[2]).astype("f")
