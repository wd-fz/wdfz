"""Check the exported teacher, including the two-handed prop across read_loop."""

import hashlib
import io
import json
from pathlib import Path

import numpy as np
from PIL import Image

from glbio import Glb
from raster import silhouette
from refviews import load_views
from regions import ignore_mask
from clearance import Rig
import paths


def contacts(glb, skin, book, frames=25):
    """Lowest cover height above the fingertips under each half, in millimetres.

    Project each downward-facing cover triangle onto XZ and intersect the
    vertical lines through the hand vertices using exact barycentric weights.
    """
    action = next(a for a in glb.doc["animations"] if a["name"] == "read_loop")
    rig = Rig(glb)
    delta = {"L": [], "R": []}
    for u in np.linspace(0, 1, frames):
        mats = rig.pose(action, u)
        B = rig.skin(book, mats)
        H = rig.skin(skin, mats)
        a, b, c = B[book["indices"]].transpose(1, 0, 2)
        n = np.cross(b - a, c - a)
        bottom = n[:, 1] < -0.52 * np.linalg.norm(n, axis=1)
        a, b, c = a[bottom], b[bottom], c[bottom]

        def cross_xz(v, w):
            return v[..., 0] * w[..., 2] - v[..., 2] * w[..., 0]

        area = cross_xz(b - a, c - a)
        for label, sign in [("L", 1), ("R", -1)]:
            hands = (skin["POSITION"][:, 1] < 0.88) & (skin["POSITION"][:, 0] * sign > 0)
            h = H[hands]
            q = h[:, None, :] - a
            v = cross_xz(q, c - a) / area
            w = cross_xz(b - a, q) / area
            live = (v >= 0) & (w >= 0) & (v + w <= 1)
            top = (1 - v - w) * a[:, 1] + v * b[:, 1] + w * c[:, 1]
            gap = (top - h[:, 1, None])[live]
            delta[label].append(float(1000 * gap.min()))
    return {k: [round(min(v), 4), round(max(v), 4)] for k, v in delta.items()}


def silhouette_scores(parts):
    scores = {}
    for name, view in load_views().items():
        rendered = np.zeros(view.mask.shape, bool)
        for p in parts:
            uv, _ = view.project(p["POSITION"])
            rendered |= silhouette(uv, p["indices"], view.mask.shape, sub=2) > 127
        keep = ~ignore_mask(view)[0]
        both, union = rendered & view.mask, rendered | view.mask
        scores[name] = {
            "full": round(float(both.sum() / union.sum()), 4),
            "fit": round(float((both & keep).sum() / (union & keep).sum()), 4),
        }
    return scores


def main():
    out = Path("teacher_r06.glb")
    glb = Glb(out)
    original = Glb(paths.TEMPLATE)
    assert len(glb.doc["meshes"]) == 2 and glb.doc["meshes"][1]["name"] == "ReadingBook"
    assert len(glb.doc["meshes"][1]["primitives"]) == 1
    assert [n["name"] for n in glb.doc["nodes"]] == [n["name"] for n in original.doc["nodes"]]
    assert glb.doc["skins"][0]["joints"] == original.doc["skins"][0]["joints"]
    assert len(glb.doc["skins"][0]["joints"]) == 23
    names = [c["name"] for c in glb.doc["animations"]]
    assert names == ["read_loop", "speak_loop"]
    for now, old in zip(glb.doc["animations"], original.doc["animations"]):
        assert now["channels"] == old["channels"]
        assert len(now["samplers"]) == len(old["samplers"])
        for a, b in zip(now["samplers"], old["samplers"]):
            assert a["interpolation"] == b.get("interpolation", "LINEAR")
            for key in ["input", "output"]:
                np.testing.assert_array_equal(glb.accessor(a[key]), original.accessor(b[key]))
    parts = glb.primitives()
    for p in parts:
        assert p["indices"].max() < len(p["POSITION"]) and p["JOINTS_0"].max() < 23
        for key, attr in p.items():
            if key != "material":
                assert np.isfinite(attr).all()
        np.testing.assert_allclose(p["WEIGHTS_0"].sum(1), 1, atol=2e-6)
        np.testing.assert_allclose(np.linalg.norm(p["NORMAL"], axis=1), 1, atol=2e-4)
    P = np.vstack([p["POSITION"] for p in parts[:-1]])
    stats = dict(
        sha256=hashlib.sha256(out.read_bytes()).hexdigest(),
        joint_count=23,
        original_samplers=names,
        height_m=round(float(np.ptp(P[:, 1])), 6),
        vertices=sum(len(p["POSITION"]) for p in parts),
        triangles=sum(len(p["indices"]) for p in parts),
        images={
            im["name"]: Image.open(io.BytesIO(glb.image_bytes(i))).size
            for i, im in enumerate(glb.doc["images"])
        },
        IoU=silhouette_scores(parts[:-1]),
        read_25_frames_mm=contacts(glb, parts[0], parts[-1]),
    )
    print(json.dumps(stats, indent=2))
    assert abs(stats["height_m"] - paths.CFG["height"]) < 0.0001
    assert max(abs(value) for pair in stats["read_25_frames_mm"].values() for value in pair) < 0.2
    Path("checks.json").write_text(json.dumps(stats, indent=2) + "\n")


if __name__ == "__main__":
    main()
