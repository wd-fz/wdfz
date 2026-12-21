"""Reopen both delivered garage libraries in Blender. Units are millimetres."""

import sys
from pathlib import Path

import numpy as np
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from atelier.headlamp_check import ROOT, inspect
from glbio import Glb


def car(model, mesh):
    trees = {}
    xs = []
    for spec in mesh["primitives"]:
        name = model.doc["materials"][spec["material"]]["name"].removeprefix("Finish_")
        p = model.accessor(spec["attributes"]["POSITION"]).astype(float) * 1000.0
        faces = model.accessor(spec["indices"]).reshape(-1, 3)
        v = p[faces]
        assert np.isfinite(v).all() and len(p) == len(np.unique(faces))
        trees[name] = BVHTree.FromPolygons(
            p.tolist(), faces.tolist(), all_triangles=True
        )
        if name == "K04":
            # A shared low/high index array can address legal vertex IDs
            # while connecting opposite sides of a windscreen.
            assert np.ptp(v[:, :, 2], axis=1).max() < 224
            assert np.ptp(v[:, :, 0], axis=1).max() < 620
        elif name == "K06":
            # Separate pulls on the two doors and on both sides.
            x, y, z = p.T
            for s in [-1, 1]:
                for mid in (-763, 5):
                    handle = p[
                        (abs(x - mid) < 100) & (y > 752) & (y < 810) & (z * s > 870)
                    ]
                    assert len(handle) >= 12
                    xs.append(handle)
        elif name == "L04":
            for s in (-1, 1):
                xyz = np.unique(p[p[:, 2] * s > 0], axis=0)
                assert len(xyz) == 10, "split tail-light edge"
        elif name == "N02":
            x, y, z = p.T
            seams = p[(abs(x) < 1105) & (abs(z) > 800) & (y > 358) & (y < 944)]
            for s in [-1, 1]:
                band = seams[(abs(seams[:, 0] + 260) < 19) & (s * seams[:, 2] > 850)]
                assert np.ptp(band[:, 1]) > 565
    assert len(trees) == 8
    for a, b in (("N01", "N04"), ("N01", "L04"), ("N01", "K06"), ("N04", "K06")):
        hits = trees[a].overlap(trees[b])
        if hits:
            raise ValueError((a, b, len(hits)))
    gaps = np.array([[trees["N01"].find_nearest(v)[3] for v in group] for group in xs])
    assert len(gaps) == 4 and np.all((gaps.max(1) > 18) & (gaps.max(1) < 27))
    edges = np.array([inspect(model, mesh, side) for side in (-1, 1)])
    assert np.allclose(edges, 0.55, atol=0.01)
    return np.round(gaps.max(1), 2), np.round(edges.mean(), 3)


if __name__ == "__main__":
    for folder in ("props", "props/approved"):
        model = Glb(ROOT / "assets" / "campus" / folder / "garage_vehicle.glb")
        for item in ("sedan_low", "sedan"):
            node = next(x for x in model.doc["nodes"] if x["name"] == item)
            widths, edge = car(model, model.doc["meshes"][node["mesh"]])
            print(
                folder,
                item,
                "body, tyres, lamp lenses, alloy clear. Pull offsets",
                widths,
                "seal",
                edge,
            )
