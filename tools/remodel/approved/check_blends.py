"""Offline triangle tests in imported StudentAvatar poses and raw clip samples.

python3 tools/remodel/approved/check_blends.py . qiao
python3 tools/remodel/approved/check_blends.py . xu --take transitions
Use a project imported from the GLBs being tested. Matrices from Godot and
source triangles share local bind space. No gameplay methods are patched.
"""

import argparse
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

COUNTS = {"transitions": 7345, "fine": 4706, "starts": 5401}


def sample(root, actor, out, take):
    from clearance import Rig

    rig = Rig(actor.g)
    if take == "clips":
        records = [(c, u) for c in actor.doc["animations"] for u in np.linspace(0, 1, 201)]
        return np.stack([rig.pose(c, u) for c, u in records]), [
            f"{c['name']} {u:.4f}" for c, u in records
        ]
    subprocess.run(
        [
            "godot",
            "--headless",
            "--path",
            str(root),
            "--script",
            "res://tools/remodel/approved/inspect_blends.gd",
            "--",
            actor.role,
            str(out),
            take,
        ],
        check=True,
    )
    rows = (out / "runtime.txt").read_text().splitlines()
    names = rows[0].split()
    idx = [names.index(actor.doc["nodes"][n]["name"]) for n in rig.joints]
    total = COUNTS[take]
    if len(rows) != total + 1 or sorted(idx) != list(range(len(names))):
        raise ValueError(f"incomplete pose dump for {take}")
    data = np.fromfile(out / "runtime.bin", dtype="<f4").reshape(total, len(names), 4, 3)
    matrices = np.zeros((total, len(idx), 4, 4))
    matrices[:, :, :3] = data[:, idx].transpose(0, 1, 3, 2)
    matrices[:, :, 3, 3] = 1.0
    idle = next(c for c in actor.doc["animations"] if c["name"] == "idle_loop")
    if not np.isfinite(matrices).all() or np.max(abs(rig.pose(idle, 0.5) - matrices[0])) > 0.001:
        raise ValueError("wrong bind transforms or outdated import")
    return matrices, rows[1:]


def uniforms(actor, take):
    from portrait.motion import component

    lin = actor.role == "lin"
    prefix = "R01" if lin else "R02"
    suit = prefix + "_casualsuit"
    regions = {
        "hands": component(actor, "Skin", 1689),
        "jacket": component(actor, suit, 4910),
        "pants": component(actor, suit, 3485),
        "load": component(actor, "R01Camera" if lin else "R02Bag"),
        "strap": component(actor, prefix + "Strap"),
    }
    pairs = [
        ("hands", "hands"),
        ("hands", "jacket"),
        ("hands", "pants"),
        ("hands", "load"),
        ("hands", "strap"),
        ("load", "jacket"),
        ("load", "pants"),
        ("strap", "jacket"),
        ("jacket", "pants"),
        ("pants", "pants"),
        ("jacket", "jacket"),
    ]
    if take != "fine":
        regions.update(
            {
                "shoes": component(actor, suit, 653 if lin else 717),
                "socks": component(actor, suit, 144),
            }
        )
        pairs.extend(
            [
                ("shoes", "shoes"),
                ("socks", "socks"),
                ("pants", "shoes"),
                ("socks", "shoes"),
                ("socks", "pants"),
            ]
        )
    return regions, pairs


def qiao(actor, take):
    from portrait import plumes
    from portrait.motion import component

    suit = "R03_casualsuit"
    regions = {
        "arms": component(actor, "Skin", 2049),
        "pants": component(actor, suit, 3485),
        "shirt": component(actor, suit, 5148),
        "watch": component(actor, "CampusCloth"),
    }
    pairs = [("arms", "pants"), ("arms", "shirt"), ("watch", "pants"), ("pants", "pants")]
    if take != "fine":
        regions.update(
            {
                "shoes": component(actor, suit, 653),
                "socks": component(actor, suit, 144),
                "tip": component(actor, "R03Ponytail", region=lambda v: v[:, 1] < 1586.0),
                "wisps": component(actor, "CombedLocks", region=lambda v: plumes.mask(len(v))),
                "nape": component(
                    actor, "Skin", 8266, lambda v: (v[:, 1] < 1610.0) & (v[:, 2] > -10.0)
                ),
            }
        )
        pairs.extend(
            [
                ("arms", "arms"),
                ("arms", "watch"),
                ("watch", "shirt"),
                ("pants", "shirt"),
                ("shoes", "shoes"),
                ("socks", "socks"),
                ("pants", "shoes"),
                ("socks", "shoes"),
                ("socks", "pants"),
                ("shirt", "shirt"),
                ("tip", "nape"),
                ("wisps", "nape"),
                ("tip", "shirt"),
                ("wisps", "shirt"),
                ("tip", "tip"),
            ]
        )
    return regions, pairs


def xu(actor, take):
    from portrait.motion import component

    suit = "R04_casualsuit"
    regions = {
        "hands": component(actor, "Skin", 1689),
        "sleeves": component(actor, suit, 1440),
        "vest": component(actor, suit, 3200),
        "skirt": component(actor, suit, 1248),
        "legs": component(actor, suit, 2044),
        "shoes": component(actor, suit, 717),
    }
    pairs = [
        ("hands", "hands"),
        ("sleeves", "sleeves"),
        ("hands", "sleeves"),
        ("hands", "vest"),
        ("hands", "skirt"),
        ("hands", "legs"),
        ("sleeves", "skirt"),
        ("skirt", "skirt"),
        ("skirt", "legs"),
        ("legs", "legs"),
        ("legs", "shoes"),
        ("shoes", "shoes"),
    ]
    if take != "fine":
        regions.update(
            {
                "waist": component(actor, suit, 3200, lambda v: v[:, 1] < 1100.0),
                "neck": component(actor, "Skin", 7018, lambda v: v[:, 1] < 1510.0),
                "collar": component(actor, suit, 512),
                "fringe": component(actor, "Skin", 7612, lambda v: v[:, 1] < 1530.0),
                "band": component(actor, "R04_Headphones", 1001),
                "cups": component(actor, "R04_Headphones", 1440),
            }
        )
        pairs.extend(
            [
                ("waist", "skirt"),
                ("neck", "collar"),
                ("neck", "band"),
                ("neck", "cups"),
                ("fringe", "band"),
                ("fringe", "collar"),
                ("band", "vest"),
                ("cups", "collar"),
                ("cups", "band"),
                ("hands", "cups"),
                ("sleeves", "cups"),
            ]
        )
    return regions, pairs


def run(root, role, take):
    from finish_mesh import Finish
    from portrait.folds import prepare

    actor = Finish(root / "assets" / "characters" / "approved" / (role + ".glb"))
    regions, pairs = {"lin": uniforms, "shen": uniforms, "qiao": qiao, "xu": xu}[role](actor, take)
    if take == "starts":
        # Focus this sweep on the arm during the first step. The broader
        # transitions pass also checks footwear, hair, seams and accessories.
        pairs = [pair for pair in pairs if {"hands", "arms", "sleeves"}.intersection(pair)]
        regions = {name: regions[name] for name in {key for p in pairs for key in p}}
    with TemporaryDirectory() as temp:
        out = Path(temp)
        matrices, labels = sample(root, actor, out, take)
        path = out / "run.npz"
        np.savez(path, **prepare(regions, matrices), pairs=pairs, labels=labels)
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
        print(role, take, len(labels), "poses", len(pairs), "pairs")


def inspect(src):
    from mathutils.bvhtree import BVHTree

    with np.load(src) as job:
        pairs = job["pairs"].tolist()
        labels = job["labels"]
        parts = {
            name: (job[name + "_v"], job[name + "_t"].tolist(), job[name + "_w"])
            for name in sorted({k for p in pairs for k in p})
        }
        for i, pose in enumerate(job["poses"]):
            trees = {}
            for name, (v, tri, w) in parts.items():
                matrix = np.tensordot(w, pose[:, :3], axes=(1, 0))
                q = np.einsum("ijk,ik->ij", matrix[:, :, :3], v) + 1000 * matrix[:, :, 3]
                trees[name] = BVHTree.FromPolygons(q.tolist(), tri, all_triangles=True)
            for a, b in pairs:
                for j, k in trees[a].overlap(trees[b]):
                    if a == b and (j >= k or not set(parts[a][1][j]).isdisjoint(parts[a][1][k])):
                        continue
                    raise ValueError(f"{labels[i]} {a} face {j} crossed {b} face {k}")


if __name__ == "__main__":
    if "--" in sys.argv and "--python" in sys.argv:
        inspect(sys.argv[-1])
    else:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("root", type=Path)
        parser.add_argument("role", choices=["lin", "shen", "qiao", "xu"])
        parser.add_argument("--take", choices=[*COUNTS, "clips"])
        args = parser.parse_args()
        for phase in [args.take] if args.take else ["transitions", "fine", "clips"]:
            run(args.root.resolve(), args.role, phase)
