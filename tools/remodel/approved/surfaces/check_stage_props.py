"""Independent Blender checks on the serialized desk and five drinks."""

import sys
from pathlib import Path

import numpy as np
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from atelier.audit import ROOT
from glbio import Glb

CAMPUS = ROOT / "assets/campus"


def mesh(p):
    return BVHTree.FromPolygons(
        (p["POSITION"].astype(float) * 1000.0).tolist(),
        p["indices"].tolist(),
        all_triangles=True,
    )


def drink(tier):
    model = Glb(CAMPUS / f"anomalies/falling/q{tier}/cola.glb")
    lid, can, label, tab = model.primitives()
    side = mesh(can)
    paper = mesh(label)
    assert not paper.overlap(side)
    assert not paper.overlap(mesh(lid))
    assert not paper.overlap(mesh(tab))
    corners = label["POSITION"].astype(float)[label["indices"]] * 1000.0
    samples = np.vstack([corners[:, i] for i in range(3)] + [corners.mean(1)])
    gap = np.array([side.find_nearest(p)[3] for p in samples])
    assert gap.min() > 0.05 and gap.max() < 0.75, (tier, gap.min(), gap.max())
    for part in model.primitives():
        assert part["COLOR_0"].shape == (len(part["POSITION"]), 4)
        assert np.all(part["COLOR_0"][:, 3] == 1.0)
    print(
        f"q{tier}: seam clear at {len(gap)} points, {gap.min():.4f} .. {gap.max():.4f} mm"
    )


def desk():
    stock = Glb(CAMPUS / "architecture/furnishings.glb")
    top, support, feet = stock.primitives()[:3]
    assert top["material"] == "WDFZ_SLOT_F01"
    v = top["POSITION"].astype(float) * 1000.0
    assert np.allclose(v.min(0), [-390.0, 724.0, -220.0])
    assert np.allclose(v.max(0), [390.0, 761.0, 220.0])
    assert np.isclose(feet["POSITION"][:, 1].min(), 0.0, atol=1.0e-7)
    assert support["POSITION"][:, 1].max() < 0.74
    tree = mesh(top)
    count = 0
    for x in range(-370, 371, 37):
        for z in range(-200, 201, 20):
            for s, h, want in [(-1, 700.0, 724.0), (1, 790.0, 761.0)]:
                loc, normal, face, _ = tree.ray_cast((x, h, z), (0, -s, 0), 100.0)
                assert loc and abs(loc.y - want) < 0.001
                assert s * normal.y > 0.999
                uv = top["TEXCOORD_0"][top["indices"][face]]
                assert abs(np.linalg.det(uv[1:] - uv[0])) > 1.0e-9
                count += 1
    print(f"Desk: upper/lower surface, winding and UVs, {count} rays")


if __name__ == "__main__":
    desk()
    for level in range(5):
        drink(level)
