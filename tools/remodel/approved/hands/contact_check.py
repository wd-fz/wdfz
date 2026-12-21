"""Measure first-person contacts from contact_samples.gd on real GLB triangles.

All distance calculations are in millimetres, and are clipped above 1.5 mm.
This checks sampled positions, not continuous collision during gameplay.
"""

import argparse
import json
import sys
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path

import fcl
import numpy as np
from scipy.spatial import ConvexHull
from scipy.spatial.transform import Rotation as Rot

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fidelity.assets import Asset
from fidelity.equipment import surfaces

ROOT = Path(__file__).resolve().parents[4] / "assets/campus"


def axis(a, b):
    x = np.asarray(a) / np.linalg.norm(a)
    y = np.array(b) - x * (x @ b)
    y = y / np.linalg.norm(y)
    return np.stack([x, y, np.cross(x, y)], axis=1)


def surf(v, t):
    b = fcl.BVHModel()
    b.beginModel(len(v), len(t))
    b.addSubModel(np.ascontiguousarray(v, float), np.ascontiguousarray(t, np.int32))
    b.endModel()
    return fcl.CollisionObject(b)


moving = [
    "open_umbrella",
    "open_map",
    "chalk_box",
    "medicine_bottle",
    "bottle_cap",
    "loose_pill",
    "open_medkit",
    "used_medkit",
    "dressing",
    "foil_tab",
    "open_snack",
    "strap_watch",
]


@lru_cache(None)
def libprop(p):
    return Asset(ROOT / (p + ".glb"))


@lru_cache(None)
def equip(key, level=2):
    lib = (
        "hands/approved/gesture_objects"
        if level >= 2
        else "hands/gesture_objects"
        if key in moving
        else "props/school_objects"
    )
    a = libprop(lib)
    b = []
    i = []
    off = 0
    for p in surfaces(a, key):
        v = p["POSITION"].astype(float) * 1.0e3
        i.append(p["indices"].astype(int) + off)
        b.append(v)
        off += len(v)
    return np.vstack(b), np.vstack(i)


@lru_cache(None)
def bind(role, side):
    return skin_data(libprop(f"hands/approved/{role}_{side}"))


def skin_data(a):
    bones = [a.doc["nodes"][j]["name"] for j in a.doc["skins"][0]["joints"]]
    tr = []
    off = 0
    for part in a.parts:
        tr.append(part["indices"].astype(int) + off)
        off += len(part["POSITION"])
    t = np.vstack(tr)
    p = np.vstack([part["POSITION"] for part in a.parts])
    j = np.vstack([part["JOINTS_0"] for part in a.parts]).astype(int)
    w = np.vstack([part["WEIGHTS_0"] for part in a.parts])
    q = np.zeros((len(p), len(bones), 4))
    base = np.c_[p, np.ones(len(p))]
    np.add.at(q, (np.arange(len(j))[:, None], j), base[:, None, :] * w[:, :, None])
    return q.reshape(len(q), -1) * 1000, bones, t


def actor(row, side):
    q, n, t = bind(row["role"], side)
    b = row["sides"][side]["bones"]
    mat = np.array([b[name] for name in n]).reshape(-1, 3)
    return q @ mat, t


def clearance(q, t, v, f, th=1.5):
    def subset(q, t, v):
        # Reject an entire triangle only if all its vertices lie outside one slab.
        lower = q < v.min(0) - th
        upper = q > v.max(0) + th
        if lower.all(0).any() or upper.all(0).any():
            return None
        keep = np.ones(len(t), bool)
        for i in range(3):
            for comp in [lower, upper]:
                out = comp[:, i]
                keep &= ~(out[t[:, 0]] & out[t[:, 1]] & out[t[:, 2]])
        if not keep.any():
            return None
        ids, rev = np.unique(t[keep].reshape(-1), return_inverse=True)
        return surf(q[ids], rev.reshape(-1, 3))

    a = subset(q, t, v)
    if a is None:
        return th
    b = subset(v, f, q)
    if b is None:
        return th
    distance = fcl.distance(a, b)
    if not np.isfinite(distance):
        raise ValueError("Invalid mesh distance")
    return min(th, distance)


def check(row, hands):
    items = {}
    for v in row["sides"].values():
        if "prop" not in v:
            continue
        name = v["prop_id"]
        p, t = equip(name, row["detail"])
        q = np.array(v["prop"])
        items[name] = (p @ q[:3] + q[3] * 1.0e3, t)
    if len(hands) == 2:
        yield "L-R", clearance(*hands["L"], *hands["R"])
    for side, b in hands.items():
        for name, c in items.items():
            yield side + "-" + name, clearance(*b, *c)
    if len(items) == 2:
        yield "tools", clearance(*[item for v in items.values() for item in v])


@lru_cache(None)
def carpart(name, level):
    a = libprop("props/" + ("approved/" if level >= 2 else "") + "garage_vehicle")
    v = []
    t = []
    n = 0
    for p in surfaces(a, name):
        v.append(p["POSITION"] * 1.0e3)
        t.append(p["indices"].astype(int) + n)
        n += len(v[-1])
    return np.vstack(v), np.vstack(t)


def rotation(s):
    y = axis([1, 0, 0], [0, 0.89, -0.455])
    return y @ Rot.from_rotvec([0.0, 0.0, -np.deg2rad(57) * s]).as_matrix()


def box(c, w):
    q = (np.indices([2] * 3).reshape(3, -1).T - 0.5) * w + c
    return q, ConvexHull(q).simplices


def dial():
    a = np.arange(12) * np.pi / 6
    q = np.column_stack([12.5 * np.sin(a), 12.5 * np.cos(a), 0 * a])
    v = np.vstack([q + [0, 0, -9], q + [0, 0, 9]]) + [286, -312, -486]
    return v, ConvexHull(v).simplices


knob = dial()
bezel = box([377, -303, -509], [264, 86, 28])


def verts(a, i, p=0):
    prim = a.doc["meshes"][i]["primitives"][p]
    return a.g.accessor(prim["attributes"]["POSITION"]).astype(float), a.g.accessor(
        prim["indices"]
    ).astype(int).reshape(-1, 3)


def smooth(a, b, t):
    x = np.clip((t - a) / (b - a), 0.0, 1.0)
    return x * x * (3.0 - 2.0 * x)


@lru_cache(None)
def fixture(mode):
    if mode == "keyboard":
        a = libprop("props/terminal_controls")
        q, t = verts(a, 0)
        pieces = [(q * 1e3 - [31.0, 1069.0, 135.5], t)]
    else:
        a = libprop("scenes/admin1")
        pieces = []
        for i in [53, 55] if mode == "door" else [47, 46]:
            q, t = verts(a, i)
            if mode == "door":
                q = (q - [-20.739, 1.02, 5.8075]) * [-1e3, 1e3, -1e3]
            else:
                q = q * 1000 - [0, 574, 24]
            pieces.append((q, t))
    return pieces


def parts(row, hands):
    t = row["phase"]
    mode = row["id"]
    q, st = hands["R"]
    q = q / 0.82
    if mode == "door":
        q -= np.array([75, -73, -535])
    elif mode == "drawer":
        q -= np.array([64, -68, -552 + 67 * smooth(0.407, 0.673, t)])
    else:
        q = (q - [67, -60, -489]) @ axis([1, 0, 0], [0, 0.454, 0.891])
    return q, st


def falling(t):
    u = min(1, max(0, (t - 0.56) * 0.85 / 0.2)) ** 2
    m = Rot.from_rotvec([0, 0.2 * u, 0]).as_matrix()
    return np.vstack(
        [m.T, ([6.0, -123.0, -413.0] + np.array([-25, -390, -13]) * u) * 0.001]
    )


def checks(row):
    mode = row["id"]
    phase = row["phase"]
    tier = row["detail"]
    hands = {s: actor(row, s) for s in row["sides"]}
    if not hands:
        if mode == "pickup" and abs(phase - 1) < 1e-6:
            return
        raise ValueError("No hands visible in " + mode)
    yield from check(row, hands)
    if mode in ["wheel", "radio"]:
        turn = rotation(phase if mode == "wheel" else 0.25)
        for side, (p, t) in hands.items():
            yield (
                side + "-rim",
                clearance(
                    (p - [-7, -197, -392]) @ turn, t, *carpart("driver_rim", tier)
                ),
            )
            yield side + "-knob", clearance(p, t, *knob)
            yield side + "-bezel", clearance(p, t, *bezel)
    if mode in ["door", "drawer", "keyboard"]:
        q, t = parts(row, hands)
        for i, (v, f) in enumerate(fixture(mode)):
            yield mode + str(i), clearance(q, t, v, f)
    if mode in ["pickup", "drop"] and "R" in hands:
        p, t = hands["R"]
        if "prop" not in row["sides"]["R"]:
            tr = falling(phase if mode == "drop" else 0)
            yield (
                "loose-box",
                clearance((p - 1000 * tr[3]) @ tr[:3].T, t, *equip("chalk_box", tier)),
            )
        if mode == "pickup":
            yield (
                "desk",
                clearance(p, t, *box([-294.0, -138.0, -483.0], [780, 30, 440])),
            )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("samples", type=Path)
    parser.add_argument(
        "--subset", action="store_true", help="Allow a restricted shot list"
    )
    args = parser.parse_args()
    counts = Counter()
    actual = Counter()
    dists = defaultdict(list)
    bad = []
    with args.samples.open() as stream:
        for line in stream:
            row = json.loads(line)
            role = row["role"]
            tier = row["detail"]
            mode = row["id"]
            t = row["phase"]
            counts[role, tier, mode] += 1
            for which, dist in checks(row):
                actual[mode] += 1
                dists[mode].append(dist)
                if not np.isfinite(dist) or dist <= 1.0e-4:
                    bad.append((role, tier, mode, round(t, 5), which, dist))
    if not args.subset:
        want = Counter()
        for role in ("lin", "shen", "qiao", "xu"):
            for detail in range(5):
                for group, n in [
                    (
                        "lamp rain both phone_left phone_right walk run crouch restored",
                        1,
                    ),
                    ("watch map", 11),
                    ("wheel", 9),
                    ("radio", 41),
                    ("pill snack medkit supported chalk usb receipt cover", 21),
                    ("door drawer keyboard pickup drop", 51),
                ]:
                    if n == 51 and detail != 2:
                        continue
                    if n in [9, 41, 21] and detail not in (0, 2):
                        continue
                    for name in group.split():
                        want[role, detail, name] = n
        if want != counts:
            raise ValueError((want - counts, counts - want))
    if not actual:
        raise ValueError("Empty contact set")
    for mode, n in sorted(actual.items()):
        print(mode, n, round(min(dists[mode]), 5), "mm")
    print(
        sum(counts.values()),
        "poses,",
        sum(actual.values()),
        "pairs,",
        len(bad),
        "intersections",
    )
    if bad:
        for row in bad[:15]:
            print(*row)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
