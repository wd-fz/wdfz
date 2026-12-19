"""Check the shipped R06 GLB, including imported loops and animated transport."""

import subprocess
from io import BytesIO
from pathlib import Path

import numpy as np
from check_rotations import area, widths
from clearance import Rig
from finish_mesh import Finish
from PIL import Image
from pupils.parts import piece
from scipy.spatial import cKDTree
from sculpt_cast import checked

from . import hands, topology
from .build import PARTS, SOURCE, generate


def check_layout(before, after):
    for key in ("skins", "animations", "nodes", "scenes"):
        if before.doc[key] != after.doc[key]:
            raise ValueError(f"teacher {key} layout")
    keep = set()
    for clip in before.doc["animations"]:
        for sampler in clip["samplers"]:
            keep.update((sampler["input"], sampler["output"]))
    keep.update(skin["inverseBindMatrices"] for skin in before.doc["skins"])
    for i in keep:
        if not np.array_equal(before.g.accessor(i), after.g.accessor(i)):
            raise ValueError(f"teacher animation or bind matrix {i}")
    for i, _ in enumerate(zip(before.doc["images"], after.doc["images"], strict=True)):
        a = before.g.image_bytes(i)
        b = after.g.image_bytes(i)
        with Image.open(BytesIO(a)) as src, Image.open(BytesIO(b)) as dst:
            if src.size != dst.size or src.mode != dst.mode or len(b) > len(a):
                raise ValueError(f"teacher texture budget {i}")
    triangles = 0
    for src, dst in zip(before.parts, after.parts, strict=True):
        mat = src["material"]
        if dst["material"] != mat or len(dst["POSITION"]) > len(src["POSITION"]):
            raise ValueError(f"teacher surface or vertices {mat}")
        if (
            len(src["indices"]) != len(dst["indices"])
            or np.min(np.linalg.norm(area(dst), axis=1)) <= 1.0e-12
        ):
            raise ValueError(f"teacher triangle budget or collapsed triangle {mat}")
        if not all(np.isfinite(p).all() for k, p in dst.items() if k != "material"):
            raise ValueError(f"teacher nonfinite {mat}")
        w = dst["WEIGHTS_0"]
        if w.min() < 0 or abs(w.sum(1) - 1).max() > 2.0e-6 or dst["JOINTS_0"].max() >= 23:
            raise ValueError(f"teacher skinning {mat}")
        triangles += len(dst["indices"])

    def span(c):
        # The reader is hidden outside read_loop and must not prop up the silhouette.
        return widths([p for p in c.parts if p["material"] != "R06_ReadingBook"])

    ratio = np.min(span(after) / span(before))
    if ratio < 0.95:
        raise ValueError(f"teacher projected width {ratio:.4f}")
    print(f"teacher min projected width {ratio:.4f}, {triangles} triangles")
    return len(after.parts), triangles


def pose_data(before, after, frames):
    rig = Rig(after.g)
    poses = []
    read = []
    for clip in after.doc["animations"]:
        for t in np.linspace(0, 1, frames):
            poses.append(rig.pose(clip, t))
            read.append(clip["name"] == "read_loop")
    data = dict(poses=np.array(poses), read=np.array(read))
    if sum(read) != frames:
        raise ValueError("missing read_loop")
    groups = {k: PARTS[k] for k in ("v", "cap", "coat", "hands", "pants", "eyes")}
    groups.update(
        book=("R06_ReadingBook",), frame=("R06_Gunmetal",), glass=("ClearPrescriptionGlass",)
    )
    for name, args in groups.items():
        p, v, f, mask, back = piece(after, *args)
        u = np.unique(back, return_index=True)[1]
        idx = np.flatnonzero(mask)[u]
        if name == "hands":
            _, original, t, sel, remap = piece(before, *args)
            if not np.array_equal(sel, mask):
                raise ValueError("teacher hand loops")
            data["digits"] = hands.digits(original, t).argmin(0)[remap[u]]
        data[name] = v
        data[name + "_t"] = f
        data[name + "_j"] = p["JOINTS_0"][idx]
        data[name + "_w"] = p["WEIGHTS_0"][idx]
    hair = after.by_name("R06_CombedHair")
    data.update(
        hair=hair["POSITION"].astype(float) * 1.0e3,
        hair_t=hair["indices"],
        hair_j=hair["JOINTS_0"],
        hair_w=hair["WEIGHTS_0"],
    )
    v = data["v"]
    coat = data["coat"]
    error, match = cKDTree(v).query(coat)
    ct = np.flatnonzero(error < 0.0001)
    if len(ct) != 40 or len(np.unique(match[ct])) != 40:
        raise ValueError("teacher collar seam")
    data["ct"], data["ring"] = ct, match[ct]
    f = data["cap_t"]
    levels = topology.order(data["cap"], f, next(topology.loops(f)))
    data["edge"] = levels[f].min(axis=1) < 2
    return data


def test(before, after, frames, work):
    path = work / "teacher.motion.npz"
    np.savez(path, **pose_data(before, after, frames))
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
            str(Path(__file__).with_name("motion.py")),
            "--",
            str(path),
        ],
        check=True,
    )


def replay(source, result, work, frames):
    before = checked(source, SOURCE)
    after = Finish(result)
    count, triangles = check_layout(before, after)
    expected = generate(source.parents[3], work)
    if expected.read_bytes() != result.read_bytes():
        raise ValueError("teacher failed offline replay")
    test(before, after, frames, work)
    return count, triangles, source.stat().st_size, result.stat().st_size
