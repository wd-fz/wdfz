"""Check skin, nails and both cuffs against V05f and the two V06f grips."""

from pathlib import Path
import sys

import fcl
import numpy as np

from atlas import Template, DEST


def surface(v, f):
    b = fcl.BVHModel()
    b.beginModel(len(v), len(f))
    b.addSubModel(np.asarray(v, float), np.asarray(f, np.int32))
    b.endModel()
    return fcl.CollisionObject(b)


def props(name):
    data = Template(DEST / "gesture_objects.glb")
    mesh = next(n["mesh"] for n in data.doc["nodes"] if n["name"] == name)
    return [
        surface(
            data.arr(p["attributes"]["POSITION"]) * 1000,
            data.arr(p["indices"]).reshape(-1, 3),
        )
        for p in data.doc["meshes"][mesh]["primitives"]
    ]


def parts(role, side):
    data = Template(DEST / f"{role}_{side}.glb")
    for prim in data.doc["meshes"][0]["primitives"]:
        fields = prim["attributes"]
        p = data.arr(fields["POSITION"])
        pos = np.c_[p, np.ones(len(p))]
        bones = data.arr(fields["JOINTS_0"]).astype(int)
        weights = data.arr(fields["WEIGHTS_0"])
        tri = data.arr(prim["indices"]).reshape(-1, 3)
        # Joint groups 3:6 and 6:9 are the thumb and index. Test the remaining
        # geometry too, including the underside of the palm and the sleeve.
        label = np.where(
            (bones[:, 0] >= 3) & (bones[:, 0] < 9), (bones[:, 0] - 3) // 3, 2
        )
        for digit in np.unique(label):
            keep = tri[(label[tri] == digit).any(1)]
            ids, inv = np.unique(keep, return_inverse=True)
            yield digit, inv.reshape(-1, 3), pos[ids], bones[ids], weights[ids]


def measure(frames, skin, objects):
    distances = np.full((len(frames), 3), np.inf)
    for digit, faces, p, j, w in skin:
        for i, pose in enumerate(frames):
            v = np.einsum("nijk,nj,ni->nk", pose[j], p, w) * 1000
            best = distances[i, digit]
            # Skip the sleeve when the two enclosing boxes are disjoint
            # and farther apart than the best distance for this group.
            if best < np.linalg.norm(
                np.maximum(np.maximum(v.min(0) - 50, -50 - v.max(0)), 0)
            ):
                continue
            hand = surface(v, faces)
            for obj in objects:
                best = min(best, fcl.distance(hand, obj))
            distances[i, digit] = best
    return distances


def main(path):
    raw = np.fromfile(path, "<f4").reshape(4, 3, 11, 18, 4, 3)
    usb, card = props("usb"), props("card")
    readings = []
    for r, role in enumerate(["lin", "shen", "qiao", "xu"]):
        for g, (key, side, objects) in enumerate(
            [("usb", "R", usb), ("card", "L", card), ("card", "R", card)]
        ):
            d = measure(raw[r, g], parts(role, side), objects)
            print(
                role,
                key,
                side,
                "min mm",
                d.min(0).round(4),
                "pad max",
                d[:, :2].max().round(4),
                flush=True,
            )
            readings.append(d)
    all_dist = np.concatenate(readings)
    assert np.isfinite(all_dist).all() and all_dist.min() > 0
    assert all_dist[:, :2].max() < 1.0
    print(len(all_dist), "grips, gap range (mm)", all_dist.min(), all_dist[:, :2].max())


if __name__ == "__main__":
    main(Path(sys.argv[1]))
