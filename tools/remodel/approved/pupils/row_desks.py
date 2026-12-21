"""Blender. Test the static R05 seats against desk clutter in all teaching floors."""

import base64
import json
import sys
from pathlib import Path

import numpy as np
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from glbio import Glb

ASSETS = Path(__file__).resolve().parents[4] / "assets"
ROWS = (7, 8, 10, 11, 13, 14)


def clutter(folder, room):
    layout = json.loads((ASSETS / "campus/layout" / (room + ".json")).read_text())
    school = Glb(folder / "scenes" / (room + ".glb"))
    grid = np.array([[cell == "d" for cell in row] for row in layout["grid"]])
    origin = [layout["cols"] * 0.5, 0.0, layout["rows"] * 0.5]
    # Both the grid and the packed instance matrices are in scene metres.
    # The student faces west, at x+.82 along the tile, with paired rows
    # shifted by +/-11 cm. Collect triangles in the seated actor's frame.
    for node in school.doc["nodes"]:
        if "mesh" not in node:
            continue
        raw = node.get("extras", {}).get("wdfz_instances")
        if raw:
            matrices = np.frombuffer(base64.b64decode(raw), "<f").reshape(-1, 4, 3)
            poses = matrices[(matrices[:, 3, 1] > 0.71) & (matrices[:, 3, 1] < 1.03)]
            if not len(poses):
                continue
        for part in school.doc["meshes"][node["mesh"]]["primitives"]:
            v = school.accessor(part["attributes"]["POSITION"]).astype(float)
            t = school.accessor(part["indices"]).reshape(-1, 3)
            if raw:
                points = v @ poses[:, :3] + poses[:, 3:4]
                tri = points[:, t].reshape(-1, 3, 3)
            else:
                # Loose pencils and papers can be baked into a room surface.
                active = (v[:, 1] > 0.705) & (v[:, 1] < 1.05)
                tri = v[t[active[t].all(1)]]
            if not len(tri):
                continue
            tri += origin
            c, _, r = np.floor(tri.mean(1)).astype(int).T
            ok = (c >= 0) & (c < grid.shape[1]) & np.isin(r, ROWS)
            take = ok & grid[r.clip(0, len(grid) - 1), c.clip(0, grid.shape[1] - 1)]
            if not take.any():
                continue
            c, r = c[take], r[take]
            z = r + np.where(np.isin(r, ROWS[::2]), 0.61, 0.39)
            pos = np.stack([c + 0.82, np.zeros(len(c)), z], 1)
            local = (tri[take] - pos[:, None])[:, :, [2, 1, 0]] * [-1.0, 1.0, 1.0]
            hit = (local.max(1) > [-0.30, 0.705, -0.63]).all(1) & (
                local.min(1) < [0.30, 1.05, -0.19]
            ).all(1)
            if hit.any():
                yield local[hit]


def main():
    model = Path(sys.argv[sys.argv.index("--") + 1]) if "--" in sys.argv and sys.argv[-1] != "--" else ASSETS / "characters/approved/classmates.glb"
    rows = Glb(model).primitives()
    seated = {}
    for part in rows:
        for n in range(6):
            w = 0.96 + n * 0.016
            p = part["POSITION"] * [w, 1.0, w]
            seated[part["material"], n] = BVHTree.FromPolygons(
                p.tolist(), part["indices"].tolist(), all_triangles=True
            )
    checked = 0
    for quality in ("campus_q0", "campus_q1", "campus", "campus_q3", "campus_q4"):
        for floor in range(1, 6):
            pieces = list(clutter(ASSETS / quality, "teach" + str(floor)))
            if not pieces:
                if quality != "campus_q0" or floor == 1:
                    raise ValueError(f"No desk items in {quality} floor {floor}")
                continue
            tri = np.vstack(pieces)
            v = tri.reshape(-1, 3)
            f = np.arange(len(v)).reshape(-1, 3)
            fixed = BVHTree.FromPolygons(v.tolist(), f.tolist(), all_triangles=True)
            for key, pupil in seated.items():
                pairs = fixed.overlap(pupil)
                if pairs:
                    point = tri[pairs[0][0]].mean(0)
                    raise ValueError(
                        f"{quality} floor {floor} {key}: {len(pairs)} intersections near {point}"
                    )
            print(quality, floor, len(tri))
            checked += len(seated)
    print("R05 desk checks:", checked)


if __name__ == "__main__":
    main()
