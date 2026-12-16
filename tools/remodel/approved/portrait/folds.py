"""Blender check of non-neighbour intersections within individual skin islands.

Run as a separate process. Keep distinct UVs on the asset. Merge matching
vertex positions only for adjacency tests and require matching influences.
"""

import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np


def prepare(parts, matrices):
    data = {"poses": matrices}
    for name, part in parts.items():
        v = part.part["POSITION"].astype(float) * 1e3
        joints = part.part["JOINTS_0"]
        weights = part.part["WEIGHTS_0"]
        _, index, remap = np.unique(v, axis=0, return_index=True, return_inverse=True)
        count = len(matrices[0])
        w = np.sum(weights[:, :, None] * np.eye(count)[joints], axis=1)
        if np.max(np.abs(w - w[index][remap])) > 2.0e-6:
            raise ValueError(f"{name} split skin weights at a UV border")
        data[name + "_v"] = v[index]
        data[name + "_t"] = remap[part.tri]
        data[name + "_w"] = w[index]
    return data


def inspect(parts, matrices):
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "poses.npz"
        np.savez(path, **prepare(parts, matrices))
        subprocess.run(
            [
                "blender",
                "--background",
                "--factory-startup",
                "--python-exit-code",
                "1",
                "--python",
                str(Path(__file__).resolve()),
                "--",
                str(path),
            ],
            check=True,
        )


def measure(dataset):
    from mathutils.bvhtree import BVHTree

    matrices = dataset["poses"]
    for name in [k[:-2] for k in dataset if k.endswith("_v")]:
        v, t, w = [dataset[name + "_" + key] for key in ("v", "t", "w")]
        triangles = t.tolist()
        for i, matrix in enumerate(matrices):
            transform = np.tensordot(w, matrix[:, :3], axes=(1, 0))
            q = np.einsum("vij,vj->vi", transform[:, :, :3], v) + transform[:, :, 3] * 1e3
            mesh = BVHTree.FromPolygons(q.tolist(), triangles, all_triangles=True)
            for j, k in mesh.overlap(mesh):
                if j < k and not set(triangles[j]).intersection(triangles[k]):
                    raise ValueError(f"{name} pose {i} crossed faces {j}/{k}")
        print(f"{name} {len(matrices)} poses, no non-adjacent overlaps", flush=True)


if __name__ == "__main__":
    with np.load(sys.argv[-1]) as job:
        measure(job)
