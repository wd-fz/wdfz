"""Test the world-avatar hands against each compact and detailed mesh.

Supply compact_pose.gd's trace and compact_gear.py's Blender JSON directory.
Compare the packed .tres resources with pack_gear.gd before running this check.
"""

import argparse
import json
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

import numpy as np
from atelier.audit import CAST, ROOT
from fidelity.assets import Asset
from hands.contact_check import clearance, equip, skin_data


@lru_cache(None)
def rig(role):
    return skin_data(Asset(ROOT / CAST / (role + ".glb")))


@lru_cache(None)
def prop(path, bit, detail):
    name = {1: "torch", 2: "umbrella", 4: "phone"}[bit]
    if detail == 2:
        return equip("open_umbrella" if bit == 2 else name, 2)
    data = json.loads((path / (name + ".json")).read_text())
    return np.array(data["vertices"]) * 1000, np.array(data["indices"]).reshape(-1, 3)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace", type=Path)
    parser.add_argument("shapes", type=Path)
    args = parser.parse_args()
    missing = {
        (who, level, action, bit, bone)
        for who in ("lin", "shen", "qiao", "xu")
        for level in (0, 2)
        for action in ("idle", "walk", "run", "sit", "type")
        for bit, bone in [(1, "HandR"), (2, "HandL"), (4, "HandL"), (4, "HandR")]
    }
    gaps = defaultdict(list)
    with args.trace.open() as lines:
        for line in lines:
            row = json.loads(line)
            role = row["role"]
            level = row["detail"]
            bit = row["bit"]
            key = (role, level, row["action"], bit, row["bone"])
            missing.remove(key)
            vertices, names, tris = rig(role)
            skin = np.array([row["bones"][name] for name in names]).reshape(-1, 3)
            gap = clearance(vertices @ skin, tris, *prop(args.shapes, bit, level), 3.0)
            if not 0.0001 < gap < 3.0:
                raise ValueError((key, gap))
            gaps[bit, level].append(gap)
    if missing:
        raise ValueError(missing)
    for key, distances in sorted(gaps.items()):
        print(
            key,
            len(distances),
            round(min(distances), 4),
            round(max(distances), 4),
            "mm",
        )
    print(sum(map(len, gaps.values())), "world-avatar contacts checked")


if __name__ == "__main__":
    main()
