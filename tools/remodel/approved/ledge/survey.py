"""Use the actual east wall surfaces from every packaged campus quality."""

import base64
import subprocess
from pathlib import Path

import numpy as np
from glbio import Glb
from meshutil import weld
from wraith.verify import geometry

TIERS = ("campus_q0", "campus_q1", "campus", "campus_q3", "campus_q4")


def wall(scene, east):
    doc = Glb(scene)
    for node in doc.doc["nodes"]:
        if "mesh" not in node:
            continue
        if set(node).intersection({"translation", "scale", "rotation", "matrix"}):
            raise ValueError("re-evaluate the placement of outdoor geometry")
        raw = node.get("extras", {}).get("wdfz_instances")
        for part in doc.doc["meshes"][node["mesh"]]["primitives"]:
            v = doc.accessor(part["attributes"]["POSITION"]).astype(float)
            f = doc.accessor(part["indices"]).astype(int).reshape(-1, 3)
            if raw:
                transforms = np.frombuffer(base64.b64decode(raw), "<f").reshape(-1, 4, 3)
                outer = np.abs(transforms[:, :3, 0]) @ np.abs(v).max(0) + transforms[:, 3, 0]
                m = transforms[outer >= east]
                if not len(m):
                    continue
                q = v @ m[:, :3] + m[:, 3:4]
                tri = q[:, f].reshape(-1, 3, 3)
            else:
                if v[:, 0].max() < east:
                    continue
                tri = v[f]
            tri = tri[tri[:, :, 0].max(1) >= east]
            if len(tri):
                yield tri


def packet(parts, spec, root, work):
    data = geometry(parts, spec)
    normals = []
    for p in parts[:4]:
        _, _, ids = weld(p["POSITION"].astype(float) * 1000.0, p["indices"].astype(int), 0.0002)
        normals.append(p["NORMAL"][np.unique(ids, return_index=True)[1]])
    data["ends"] = np.cumsum([len(block) for block in normals])
    data["normals"] = np.vstack(normals)
    frames = np.fromfile(work / "fence.bin", dtype="<f").reshape(-1, 26, 4, 3)
    if not len(frames) or not np.isfinite(frames).all():
        raise ValueError("missing wall placements")
    data["frames"] = frames.transpose(0, 1, 3, 2)
    # Keep one metre around the wall station, including the return
    # pillars, the main coping and all hardware in this part of each bay.
    roots = frames[:, -1, 3, :]
    for tier in TIERS:
        scene = root / "assets" / tier / "scenes/out.glb"
        faces = np.vstack(list(wall(scene, roots[:, 0].min() - 1.0)))
        left = faces[:, :, 2].min(1)
        right = faces[:, :, 2].max(1)
        stations = np.sort(roots[:, 2])
        lo = np.searchsorted(stations, left - 1.0)
        hi = np.searchsorted(stations, right + 1.0, "right")
        data[tier] = faces[hi > lo]
    np.savez(work / "fence.npz", **data)


def check(parts, spec, root, work):
    subprocess.run(
        [
            "godot",
            "--headless",
            "--path",
            str(root),
            "--script",
            "res://tools/remodel/approved/ledge/survey.gd",
            "--",
            str(work.resolve()),
        ],
        check=True,
    )
    packet(parts, spec, root, work)
    subprocess.run(
        [
            "blender",
            "-b",
            "--factory-startup",
            "-t",
            "3",
            "--python-exit-code",
            "1",
            "-P",
            str(Path(__file__).with_name("clearance_check.py")),
            "--",
            str(work / "fence.npz"),
        ],
        check=True,
    )
