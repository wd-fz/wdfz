"""Shape the existing hair ribbons against their scalp in Blender.

Only knots move. The edges of the guides, UV islands, skin weights,
materials and triangle counts of the finished GLB stay in place.
"""

import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np


def fit(skin, strips, use, clearance, cap=2.7, ceiling=np.inf):
    use = np.broadcast_to(use, strips.shape[:2])
    if not np.any(use):
        raise ValueError("Empty set of guide knots")
    with TemporaryDirectory() as tmp:
        src = Path(tmp) / "guides.npz"
        target = Path(tmp) / "result.npy"
        np.savez(
            src,
            scalp=skin["POSITION"].astype(float) * 1000.0,
            norm=skin["NORMAL"],
            tri=skin["indices"],
            path=strips.mean(2),
            mask=use,
            clearance=np.broadcast_to(clearance, use.shape),
            limit=cap,
            ceiling=np.broadcast_to(ceiling, use.shape),
        )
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
                str(src),
                str(target),
            ],
            check=True,
        )
        offset = np.load(target, allow_pickle=False)
    if offset.shape != strips.mean(2).shape or not np.isfinite(offset).all():
        raise ValueError("Invalid Blender guide displacement")
    return strips + offset[:, :, None, :]


def sculpt(source, target):
    import bmesh
    import bpy
    from mathutils.bvhtree import BVHTree

    with np.load(source) as data:
        scalp = data["scalp"]
        norm = data["norm"]
        tri = data["tri"].astype(int)
        curve = data["path"]
        lift = data["clearance"]
        limit = float(data["limit"])
        ceiling = data["ceiling"]
        mask = data["mask"]
    # Keep the real triangulation at the part and above the ears.
    mesh = bpy.data.meshes.new("Scalp")
    mesh.from_pydata(scalp.tolist(), [], tri.tolist())
    mesh.update()
    skin = bmesh.new()
    skin.from_mesh(mesh)
    skin.normal_update()
    tree = BVHTree.FromBMesh(skin)
    amount = np.zeros_like(curve)
    for i, j in zip(*np.nonzero(mask), strict=True):
        point, normal, k, _ = tree.find_nearest(curve[i, j])
        if point is None:
            raise ValueError(f"No closest surface for {i}:{j}")
        n = np.array(normal)
        if n @ norm[tri[k]].mean(0) < 0:
            n *= -1.0
        distance = (curve[i, j] - point[:]) @ n
        change = limit * np.tanh(max(lift[i, j] - distance, 0.0) / limit)
        # For a swept crown keep the ends from forming a high loop
        # above the part. Leave long free tails and other styles alone.
        change -= max(0.0, distance - ceiling[i, j])
        amount[i, j] = n * change
    # Fair the guide tangents without relaxing length into the root.
    for _ in range(3):
        amount[:, 1:-1] = 0.52 * amount[:, 1:-1] + 0.24 * (
            amount[:, 2:] + amount[:, :-2]
        )
    amount *= mask[:, :, None]
    skin.free()
    bpy.data.meshes.remove(mesh)
    np.save(target, amount)
    print(
        f"Blender: {np.count_nonzero(mask)} guided knots, max lift {np.linalg.norm(amount, axis=2).max():.3f} mm"
    )


if __name__ == "__main__":
    sculpt(*sys.argv[sys.argv.index("--") + 1 :])
