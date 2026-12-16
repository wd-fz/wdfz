"""R04. Recompute atlas, skin and motion edits. Verify the untouched streams against v0.8.3."""

import numpy as np
from check_rotations import compare
from finish_mesh import Finish

from . import (
    crew,
    qiao_motion,
    xu_action,
    xu_gloss,
    xu_mesh,
    xu_skirt,
    xu_twist,
    xu_weave,
)
from .hair import closest


def binding(ref, source, result, work):
    if result.stat().st_size > source.stat().st_size:
        raise ValueError("R04 file budget")
    # Retargeting is derived from the starting keys, never from the delivered animation.
    model = Finish(source)
    name, p, raw, t, *_ = next(xu_mesh.panels(model))
    if name != "bob":
        raise ValueError("R04 cap chart")
    xu_gloss.root_uv(p, raw, t)
    xu_weave.pads(model)
    xu_action.footwear(model)
    xu_action.gait(model)
    qiao_motion.ankle(model)
    xu_skirt.fit(model)
    xu_action.cut(model)
    xu_action.arms(model)
    xu_action.adjust(model)
    out = Finish(result)
    # Evaluate the position-dependent neck and wisp gradients at the new
    # coordinates. Use the original unmodified weights on the other joints.
    for mat in ("Skin", "R04_Locks"):
        model.by_name(mat)["POSITION"][:] = out.by_name(mat)["POSITION"]
    xu_twist.bind(model)
    for p, original in zip(model.parts, ref.parts, strict=True):
        weights = p["WEIGHTS_0"]
        if (
            weights.min() < 0.0
            or not np.allclose(weights.sum(1), 1.0, rtol=0.0, atol=1.0e-6)
            or p["JOINTS_0"].max() >= len(model.doc["skins"][0]["joints"])
        ):
            raise ValueError("R04 skin binding")
        for key in ("POSITION", "NORMAL", "TANGENT"):
            if key in p:
                p[key][:] = original[key]
    before = work / "xu-replay.glb"
    model.save(before)
    n, tris, _, size = compare(before, result)
    neck_seam(out)
    roots(out)
    return n, tris, source.stat().st_size, size


def neck_seam(actor):
    # Place each rim on the same closed polyline. The number of UV splits differs.
    loops = {}
    for n, p, mask, b, v, t, w in xu_mesh.pieces(actor):
        if n not in ("pullover", "head"):
            continue
        ids = crew.boundaries(t)
        ids = ids[v[ids, 1] < 1452.0] if n == "head" else ids[v[ids, 1] > 1390.0]
        if not np.all(w[ids, 2] == 1.0):
            raise ValueError("R04 moving seam")
        if not np.array_equal(v[b], p["POSITION"][mask].astype(float) * 1.0e3):
            raise ValueError("R04 split UV seam")
        x = v[ids]
        loops[n] = x[np.argsort(np.arctan2(x[:, 0] + 2.0, -x[:, 2] - 1.0))]

    def gap(a, b):
        edge = np.roll(b, -1, axis=0) - b
        offset = a[:, None] - b
        u = np.clip((edge * offset).sum(-1) / (edge * edge).sum(-1), 0.0, 1.0)
        return np.linalg.norm(offset - u[:, :, None] * edge, axis=2).min(1).max()

    x, y = loops["head"], loops["pullover"]
    d = max(gap(x, y), gap(y, x))
    print(f"R04 seam {len(x)} x {len(y)} vertices, {d:.6f} mm")
    if len(x) != 97 or len(y) != 64 or not np.isfinite(d) or d > 0.0004:
        raise ValueError("R04 open neck")


def roots(actor):
    points = actor.by_name("R04_Locks")["POSITION"].astype(float) * 1.0e3
    count = ([15] * 42 + [28] * 6) * 2
    first = np.r_[0, np.cumsum(count)[:-1]]
    for n, _, _, _, v, t, _ in xu_mesh.pieces(actor):
        if n == "head":
            roots = points[6384:].reshape(86, 4, 4, 3)[:, 0]
        elif n == "bob":
            roots = points[:6384].reshape(-1, 4, 3)[first]
        else:
            continue
        q = roots.reshape(-1, 3)
        foot, normal = closest(v, t, q)
        depth = ((foot - q) * normal).sum(-1)
        print(f"R04 {n}, {len(roots)} anchors, shallowest {depth.min():.3f} mm")
        if not np.isfinite(depth).all() or depth.min() < 0.08:
            raise ValueError("R04 detached strand")


def test(actor, frames):
    """Scan individual skinned components, plus the classroom seat at in-game scale."""
    from girl.braid_check import Surface

    from .motion import sweep

    parts = {}
    for name, p, mask, b, v, t, w in xu_mesh.pieces(actor):

        def part(test):
            selected = mask.copy()
            selected[mask] = test[b]
            return Surface(p, lambda _: selected)

        if name.startswith(("legs", "oxford", "hand", "sleeve", "can")) or name in (
            "head",
            "skirt",
            "collar",
            "loop",
        ):
            parts[name] = Surface(p, lambda _: mask)
        if name == "bob":
            parts["fringe"] = part(v[:, 1] < 1600.0)
        if name == "pullover":
            parts["bib"] = part(v[:, 1] > 1310.0)
            parts["waist"] = part(v[:, 1] < 1100.0)
            parts[name] = Surface(p, lambda _: mask)
    parts["strands"] = Surface(actor.by_name("R04_Locks"), lambda p: np.arange(len(p)) < 6384)
    pairs = [
        ("head", "fringe"),
        ("head", "strands"),
        ("collar", "head"),
        ("loop", "head"),
        ("fringe", "collar"),
        ("strands", "collar"),
        ("fringe", "loop"),
        ("strands", "loop"),
        ("loop", "bib"),
        ("loop", "collar"),
        ("collar", "bib"),
        ("skirt", "waist"),
        ("legsL", "legsR"),
        ("oxfordL", "oxfordR"),
        ("handL", "handR"),
    ]
    for s in "LR":
        pairs.extend(
            [
                ("oxford" + s, "legs" + s),
                ("legs" + s, "skirt"),
                ("hand" + s, "pullover"),
                ("hand" + s, "skirt"),
                ("sleeve" + s, "skirt"),
                ("sleeve" + s, "hand" + s),
                ("can" + s, "head"),
                ("can" + s, "loop"),
                ("can" + s, "collar"),
                ("can" + s, "bib"),
            ]
        )
    # The sleeve and vest overlap at their sewn armholes, and the
    # neckline shares an edge. Only independent surfaces go in this scan.
    sweep(actor, parts, pairs, frames)


def classroom(actor, furniture, frames):
    from clearance import Rig
    from girl.braid_check import Surface

    from .motion import fcl

    rig = Rig(actor.g)
    room = Finish(furniture)
    props = []
    for i, p in enumerate(room.parts[:5]):
        model = fcl.BVHModel()
        tri = p["indices"].astype(np.int32)
        v = p["POSITION"].astype(float)
        if i < 3:
            v[:, 2] -= 0.54
        model.beginModel(len(tri), len(v))
        model.addSubModel(v / 0.96, tri)
        model.endModel()
        props.append(fcl.CollisionObject(model))
    skins = [
        (n, Surface(p, lambda _: mask))
        for n, p, mask, b, v, t, w in xu_mesh.pieces(actor)
        if n.startswith(("legs", "sleeve", "oxford", "hand")) or n in ("skirt", "pullover")
    ]
    placed = 0
    for clip in actor.doc["animations"]:
        if clip["name"] not in ("sit_down", "stand_up", "sit_loop", "type_loop"):
            continue
        for u in np.linspace(0.0, 1.0, max(33, frames)):
            M = rig.pose(clip, u)
            for n, part in skins:
                obj = part.posed(M)
                for i, prop in enumerate(props):
                    if fcl.collide(obj, prop, fcl.CollisionRequest(), fcl.CollisionResult()):
                        raise ValueError(f"R04 {n} hit furniture {i} in {clip['name']} at {u:.4f}")
            placed += 1
    if not placed:
        raise ValueError("R04 missing seated clips")
    print(f"R04 classroom desk and chair, {placed} poses")
