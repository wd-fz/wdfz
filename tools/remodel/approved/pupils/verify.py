"""R05. Replay from the signed source. Evaluate skinned surfaces in metres."""

import numpy as np
from check_rotations import area, compare, widths
from clearance import Rig
from finish_mesh import Finish, unit
from meshutil import vertex_normals, weld
from portrait.motion import component, fcl, sweep
from sculpt_cast import checked
from sculpt_pupils import ACTORS

from .build import fit


def replay(source, result, work):
    role = source.stem
    actor = checked(source, ACTORS[role])
    original = actor.g.primitives()
    dst = Finish(result)
    ratio = widths(dst.parts) / widths(original)
    if ratio.min() < 0.95 or result.stat().st_size > source.stat().st_size:
        raise ValueError(f"{role} width or size budget")
    fit(actor, work, material=False)
    for src, p, q in zip(original, actor.parts, dst.parts, strict=True):
        mat = p["material"]
        for k in ("indices", "TEXCOORD_0"):
            if not np.array_equal(src[k], q[k]):
                raise ValueError(f"{mat} {k} altered")
        for k in ("POSITION", "NORMAL", "TANGENT"):
            if k in p and not np.allclose(p[k], q[k], rtol=0.0, atol=1.0e-6):
                raise ValueError(f"{mat} failed {k} replay")
        w = q["WEIGHTS_0"]
        if w.min() < 0 or abs(w.sum(1) - 1.0).max() > 2.0e-6:
            raise ValueError(f"{mat} invalid skin weights")
        if q["JOINTS_0"].max() >= len(dst.doc["skins"][0]["joints"]):
            raise ValueError(f"{mat} invalid joint")
        # Original collapsed tip and seam loops must reopen, even when
        # the old triangle faced inwards. Test against new neighbours.
        n, old = area(q), area(src)
        ratio_min = np.min(
            np.linalg.norm(n, axis=1) / np.maximum(1.0e-18, np.linalg.norm(old, axis=1))
        )
        if ratio_min < 0.18:
            raise ValueError(f"{mat} lost triangle area {ratio_min:.3f}")
        v = q["POSITION"].astype(float) * 1.0e3
        t = q["indices"]
        if mat == "R05_Fringe":
            # The thin tufts have a rectangular section. Check the
            # outward direction of each triangle against its own axis.
            center = v.reshape(-1, 4, 3).mean(1)
            reference = (v[t] - center[t // 4]).mean(1)
        else:
            u, f, _ = weld(v, t, tol=0.001)
            reference = vertex_normals(u, f)[f].mean(1)
        if (unit(reference) * unit(n)).sum(1).min() < 0.15:
            raise ValueError(f"{mat} local inversion")
    expected = work / result.name
    actor.save(expected)
    count, triangles, _, size = compare(expected, result)
    print(f"{role} min projected width vs original {ratio.min():.4f}")
    return count, triangles, source.stat().st_size, size


def layers(a):
    coat = "R05_casualsuit"
    return {
        "head": component(a, "Skin", 6857),
        "polo": component(a, "Skin", 100),
        "teeth": component(a, "teeth_base"),
        "eyes": component(a, "high-poly"),
        "hands": component(a, "Skin", 1689),
        "jacket": component(a, coat, 4910),
        "trousers": component(a, coat, 3485),
        "collar": component(a, coat, 2016),
        "socks": component(a, coat, 144),
        "shoes": component(a, coat, [653, 717]),
        "zipper": component(a, "R05_Slider"),
    }


def test(a, frames, furniture):
    group = layers(a)
    pairs = [
        ("head", "teeth"),
        ("head", "eyes"),
        ("head", "polo"),
        ("head", "jacket"),
        ("head", "collar"),
        ("polo", "collar"),
        ("polo", "jacket"),
        ("hands", "jacket"),
        ("hands", "trousers"),
        ("hands", "collar"),
        ("hands", "head"),
        ("hands", "zipper"),
        ("trousers", "jacket"),
        ("trousers", "socks"),
        ("trousers", "shoes"),
        ("jacket", "zipper"),
    ]
    sweep(a, group, pairs, frames)
    classroom(a, group, frames, furniture)


def classroom(a, group, frames, furniture):
    rig = Rig(a.g)
    props = []
    for i, p in enumerate(Finish(furniture).parts[:5]):
        model = fcl.BVHModel()
        tri = p["indices"].astype(np.int32)
        v = p["POSITION"].astype(float)
        if i < 3:
            v[:, 2] -= 0.54
        model.beginModel(len(tri), len(v))
        model.addSubModel(v, tri)
        model.endModel()
        props.append(fcl.CollisionObject(model))
    checked = 0
    for clip in a.doc["animations"]:
        if clip["name"] not in ("sit_down", "sit_loop", "stand_up", "type_loop"):
            continue
        for phase in np.linspace(0.0, 1.0, max(33, frames)):
            pose = rig.pose(clip, phase)
            for k in ("hands", "jacket", "trousers", "shoes"):
                skin = group[k].posed(pose)
                for i, prop in enumerate(props):
                    if fcl.collide(skin, prop, fcl.CollisionRequest(), fcl.CollisionResult()):
                        raise ValueError(
                            f"{a.role} {k} hit furniture {i} in {clip['name']} at {phase:.4f}"
                        )
            checked += 1
    if checked != 4 * max(33, frames):
        raise ValueError("missing seated animations")
    print(f"{a.role} classroom at bind scale, {checked} poses")
