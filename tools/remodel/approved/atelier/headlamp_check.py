"""Run in Blender. Compare both covers against their immediate neighbours."""

import sys
from itertools import combinations
from pathlib import Path

import numpy as np
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from glbio import Glb

ROOT = Path(__file__).resolve().parents[4]


def inspect(model, mesh, side):
    trees = {}
    for primitive in mesh["primitives"]:
        finish = model.doc["materials"][primitive["material"]]["name"].removeprefix("Finish_")
        if finish not in ("N01", "N02", "L02", "K06", "N09"):
            continue
        pts = model.accessor(primitive["attributes"]["POSITION"]).astype(float) * 1000
        tri = model.accessor(primitive["indices"]).reshape(-1, 3)
        v = pts[tri]
        # Include triangles extending past the box. Work in millimetres
        # to match the strip fitting, using both sides of the actual GLB.
        mask = (
            (v[:, :, 0].max(1) > 1610)
            & (v[:, :, 1].max(1) > 536)
            & ((v[:, :, 2] * side).max(1) > 210)
        )
        if not mask.any():
            raise ValueError(f"missing geometry for {finish}")
        trees[finish] = BVHTree.FromPolygons(pts.tolist(), tri[mask].tolist(), all_triangles=True)
        if finish == "N09":
            lens = np.unique(pts[pts[:, 2] * side > 0], axis=0)
    if len(trees) != 5:
        raise ValueError("incomplete headlamp assembly")
    for a, b in combinations(trees, 2):
        hit = trees[a].overlap(trees[b])
        if hit:
            raise ValueError(f"{a}/{b} crossed at {len(hit)} face pairs")
    # The upper and lower edge run along the black rubber seat.
    rows = lens[np.argsort(lens[:, 2] * side)].reshape(-1, 4, 3)
    end = rows[np.arange(len(rows))[:, None], np.argsort(rows[:, :, 1], axis=1)[:, [0, 3]]]
    distance = np.array([trees["N02"].find_nearest(p)[3] for p in end.reshape(-1, 3)])
    return distance.min(), distance.max()


def main():
    for folder in ["props", "props/approved"]:
        file = ROOT / "assets/campus" / folder / "garage_vehicle.glb"
        model = Glb(file)
        for key in ["sedan", "sedan_low"]:
            node = next(n for n in model.doc["nodes"] if n["name"] == key)
            mesh = model.doc["meshes"][node["mesh"]]
            gaps = np.array([inspect(model, mesh, side) for side in [-1, 1]])
            if not np.allclose(gaps, 0.55, atol=0.01):
                raise ValueError("light-cover trim tolerance")
            print(folder, key, "both lights clear. Trim mm:", gaps.round(3))


if __name__ == "__main__":
    main()
