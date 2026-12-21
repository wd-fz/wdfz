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
    fit(actor, work, guides=source.parents[3] / "guides", material=False)
    for src, p, q in zip(original, actor.parts, dst.parts, strict=True):
        mat = p["material"]
        # Repair the inconsistent winding on the torn sleeve. The three
        # corners of each triangle are fixed. Replay also checks their order.
        if not np.array_equal(np.sort(src["indices"], axis=1), np.sort(q["indices"], axis=1)):
            raise ValueError(f"{mat} connectivity altered")
        patch = role == "class_girl" and mat == "R05_FrayedSleeve"
        chart = role == "class_girl" and mat in {"R05_FrayedSleeve", "teeth_base", "R05_Wisps"}
        for k, reprojected in (("indices", patch), ("TEXCOORD_0", chart)):
            target = p if reprojected else src
            if not np.array_equal(target[k], q[k]):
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
    girl = a.role == "class_girl"
    group = {
        "head": component(a, "Skin", 6616 if girl else 6857),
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
    if not girl:
        group["polo"] = component(a, "Skin", 100)
        return group
    # Both edges of the ribbing are sewn. Only omit the incident strip
    # when querying the garment that shares that particular edge.
    knit = "R05_Jersey"
    group["polo"] = component(a, knit)
    group["to_neck"] = component(a, knit, region=lambda q: np.arange(len(q)) // 81 < 18)
    group["to_coat"] = component(a, knit, region=lambda q: np.arange(len(q)) // 81 > 1)
    for key, mat in [
        ("tear", "R05_FrayedSleeve"),
        ("braid", "R05_Braid"),
        ("cord", "R05_Piping"),
        ("temple", "R05_Flyaways"),
    ]:
        group[key] = component(a, mat)
    return group


def test(a, frames, furniture):
    group = layers(a)
    pairs = [
        ("head", "teeth"),
        ("head", "eyes"),
        ("head", "to_neck" if a.role == "class_girl" else "polo"),
        ("head", "jacket"),
        ("head", "collar"),
        ("polo", "collar"),
        ("to_coat" if a.role == "class_girl" else "polo", "jacket"),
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
    if a.role == "class_girl":
        pairs.extend(
            [("collar", "jacket"), ("tear", "jacket"), ("tear", "hands"), ("zipper", "polo")]
        )
        pairs.extend(
            ("braid", k) for k in ("head", "hands", "temple", "collar", "polo", "cord", "jacket")
        )
        pairs.extend(("temple", k) for k in ("head", "hands", "collar", "cord", "jacket"))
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
            parts = ("hands", "jacket", "trousers", "shoes")
            if a.role == "class_girl":
                parts += ("braid", "tear")
            for k in parts:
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
