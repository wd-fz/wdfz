"""Verify X01–X07 budgets, seams, both animation cycles and swept head clearance."""

import subprocess
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path

import numpy as np
from check_rotations import area, widths
from clearance import Rig
from finish_mesh import Finish
from meshutil import weld
from PIL import Image
from pupils.shape import normal, unit
from sculpt_cast import checked

from .build import MODEL, SOURCE


@dataclass(frozen=True)
class Layout:
    model: Path
    source: str
    head: int
    shoe: int

    @property
    def actor(self):
        return self.model.stem


X01 = Layout(MODEL, SOURCE, 8, 6)


def layout(before, after, spec=X01, pendant=None):
    for key in ("skins", "animations", "scenes", "textures", "images"):
        if before.doc.get(key) != after.doc.get(key):
            raise ValueError(f"{spec.actor}: changed {key} layout")
    nodes = after.doc["nodes"]
    moving = (0, 5, 25)
    if spec.actor in ("x07", "x07b"):
        # Only the three calibrated L-arm pivots may move. The inverse
        # bind must undo the new rest pose at each of these pivots.
        from pane.touch import anchors
        anchors(before)
        rig = Rig(after.g)
        for i in (8, 9, 10):
            origin = -rig.ibm[rig.joints.index(i), :3, 3]
            if not np.allclose(origin, -rig.ibm[rig.joints.index(i-1), :3, 3] + nodes[i]["translation"], atol=1e-7):
                raise ValueError(f"incorrect pane pivot {i}")
    if pendant is not None:
        # X05 moves its last primitive to a single child below Visage.
        parent = 2 if spec.actor == "sit" else 25
        moving = (0, 2) if spec.actor == "sit" else moving
        if nodes[parent]["children"] != [len(nodes)-1] or nodes[-1] != pendant:
            raise ValueError("wrong attachment point for the ponytail")
        if [len(m["primitives"]) for m in after.doc["meshes"]] != [4,6,1]:
            raise ValueError("unexpected X05 surface split")
        nodes = nodes[:-1]
    for i, (a, b) in enumerate(zip(before.doc["nodes"], nodes, strict=True)):
        if a != b and i not in moving:
            raise ValueError(f"changed joint or attachment {i}")
    for clip in before.doc.get("animations", []):
        for sampler in clip["samplers"]:
            n = sampler["input"]
            if not np.array_equal(before.g.accessor(n), after.g.accessor(n)):
                raise ValueError(f"animation times changed in {clip['name']}")
    for i in range(len(before.doc["images"])):
        a, b = before.g.image_bytes(i), after.g.image_bytes(i)
        with Image.open(BytesIO(a)) as src, Image.open(BytesIO(b)) as dest:
            if (src.size, src.mode, src.format) != (dest.size, dest.mode, dest.format) or len(
                b
            ) > len(a):
                raise ValueError(f"{spec.actor} image {i}")
    for j, (p, q) in enumerate(zip(before.parts, after.parts, strict=True)):
        if p["material"] != q["material"] or set(p) != set(q):
            raise ValueError(f"{spec.actor} surface {j}")
        if any(len(q[k]) > len(p[k]) for k in ("POSITION", "indices")):
            raise ValueError(f"surface {j} exceeds geometry budget")
        if any(not np.isfinite(a).all() for k, a in q.items() if k != "material"):
            raise ValueError(f"non-finite values in surface {j}")
        if np.linalg.norm(area(q), axis=1).min() <= 1.0e-12:
            raise ValueError(f"collapsed triangle in surface {j}")
    body = np.min(widths(after.parts[: spec.head]) / widths(before.parts[: spec.head]))
    head = after.parts[spec.head :]
    if pendant is not None:
        head[-1] = dict(head[-1], POSITION=head[-1]["POSITION"] + pendant["translation"])
    face = np.min(widths(head) / widths(before.parts[spec.head :]))
    if min(body, face) < 0.95:
        raise ValueError(f"projected width regression: {body}, {face}")
    print(f"{spec.actor}: projected minimum body {body:.4f}, head {face:.4f}")


def geometry(parts, spec=X01, *, seated=False):
    data = {}
    joints = []
    weights = []
    for label, items in [("body", parts[: spec.head]), ("head", parts[spec.head :])]:
        v = []
        t = []
        for p in items:
            pos = p["POSITION"].astype(float) * 1000.0
            indices = p["indices"].astype(int)
            orient = normal(pos, indices) * unit(p["NORMAL"][indices].mean(1))
            if orient.sum(1).min() <= 0:
                raise ValueError(f"backwards normals in {p['material']}")
            q, f, b = weld(pos, indices, tol=0.0002)
            t.append(f + sum(map(len, v)))
            v.append(q)
            if label != "body" or seated:
                continue
            j = p["JOINTS_0"].astype(int)
            w = p["WEIGHTS_0"].astype(float)
            if j.min() < 0 or j.max() >= 23 or w.min() < 0 or abs(w.sum(1) - 1.0).max() > 0.0001:
                raise ValueError(f"weights in {p['material']}")
            w /= w.sum(1, keepdims=True)
            # UV cuts must not open under animation. Influence order can differ.
            unique = np.unique(b, return_index=True)[1]
            packed = np.zeros((len(pos), 23))
            np.add.at(packed, (np.arange(len(pos))[:, None], j), w)
            if not np.allclose(packed, packed[unique][b], rtol=0.0, atol=0.0001):
                raise ValueError(f"split weights in {p['material']}")
            if packed[:, 4].any():
                raise ValueError("Head must only drive the rigid face")
            joints.append(j[unique])
            weights.append(w[unique])
        data[label] = np.vstack(v)
        data[label + "_t"] = np.vstack(t)
    if seated:
        return data
    data["j"] = np.vstack(joints)
    data["w"] = np.vstack(weights)
    return data


def test(parts, poses, work, frames, spec=X01):
    data = geometry(parts, spec)
    data["actor"] = spec.actor
    for name, sequence in poses.items():
        if name in ("press","chase"):
            data[name] = sequence
            continue
        # More frequent sampling for clearance than for the full BVH pass.
        sole = np.array([Rig.skin(parts[spec.shoe], m)[:, 1].min() * 1000.0 for m in sequence])
        # A rest-only leg can pick up sub-micron float error in inverse binds.
        low = -0.0001 if name in ("drill", "press") else 0.0
        if sole.min() < low or sole.max() > 1.4:
            raise ValueError(f"{name} sole out of range, {sole.min()}, {sole.max()}")
        print(
            f"{spec.actor}: {name} sole {sole.min():.3f}–{sole.max():.3f} mm, {len(sole)} samples"
        )
        data[name] = sequence[np.rint(np.linspace(0, len(sequence) - 1, frames)).astype(int)]
    path = work / "motion.npz"
    np.savez(path, **data)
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


def inspect_model(source, target, work, frames, spec=X01):
    before = checked(source, spec.source)
    after = Finish(target)
    layout(before, after, spec)
    rig = Rig(after.g)
    poses = {}
    for clip in after.doc["animations"]:
        key = clip["name"].removesuffix("_loop")
        m = np.stack([rig.pose(clip, t) for t in np.linspace(0.0, 1.0, max(257, frames))])
        anchor = m[:, 4] @ np.linalg.inv(rig.ibm[4].astype(float))
        poses[key] = np.concatenate((m, anchor[:, None]), axis=1)
    test(after.parts, poses, work, frames, spec)
    print(
        f"{spec.actor}: {sum(len(p['POSITION']) for p in after.parts)} vertices, "
        f"{sum(len(p['indices']) for p in after.parts)} triangles, "
        f"{source.stat().st_size} → {target.stat().st_size} bytes"
    )
