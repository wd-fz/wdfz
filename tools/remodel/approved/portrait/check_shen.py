"""Exact data budget, pose clearances and attachment checks for R02."""

import numpy as np
from check_rotations import area, compare
from finish_mesh import Finish
from portrait import satchel, uniform
from portrait.landmarks import head


def binding(ref, source, result, work):
    out = Finish(result)
    model = Finish(source)
    from . import check_posture

    # Derive the collar weights on the finished neck. Below the collar
    # use the original clothing, the original rig and the original clips.
    old = model.by_name("Skin")
    _, _, guide = head(model)
    old["POSITION"][guide >= 0] = out.by_name("Skin")["POSITION"][guide >= 0]
    uniform.panels(model)
    uniform.lay_lapel(model)
    satchel.taper(model)
    check_posture.replay(ref, model, out, "shen")
    ref.by_name("R02Bag")["WEIGHTS_0"][:] = [0.41, 0.0, 0.59, 0.0]
    strap = ref.by_name("R02Strap")
    satchel.bind(strap, len(ref.doc["skins"][0]["joints"]))
    for name in ("Skin", "R02_casualsuit", "R02Bag", "R02Strap"):
        w = ref.by_name(name)["WEIGHTS_0"]
        if not np.allclose(w.sum(1), 1.0, atol=1e-6, rtol=0) or w.min() < 0.0:
            raise ValueError(f"invalid {name} weight")
    # In the original strap both rails ran the wrong way around for
    # four stations. Check the exact original eight reversed faces, then
    # compare against a copy with just those four point pairs swapped.
    changed = np.flatnonzero((area(strap) * area(out.by_name("R02Strap"))).sum(1) <= 0.0)
    if not np.array_equal(changed, np.arange(153, 161)):
        raise ValueError("R02 shoulder twist")
    v = strap["POSITION"].reshape(2, 165, 3)
    v[:, 77:81] = v[::-1, 77:81].copy()
    if result.stat().st_size > source.stat().st_size:
        raise ValueError("R02 file budget")
    template = work / "shen.glb"
    ref.save(template)
    surfaces, triangles, _, size = compare(template, result)
    return surfaces, triangles, source.stat().st_size, size


def attachments(actor):
    """Both ends are buried in the crown, not merely near the top."""
    from girl.braid_check import Surface, fcl

    joints = len(actor.doc["skins"][0]["joints"])
    rest = np.eye(4)[None].repeat(joints, axis=0)
    p = actor.by_name("R02Glasses")
    hardware = []
    for lo, hi in ((0, 288), (288, 576), (576, 620), (620, 732), (732, 844)):
        mask = (np.arange(len(p["POSITION"])) >= lo) & (np.arange(len(p["POSITION"])) < hi)
        hardware.append(Surface(p, lambda _: mask).posed(rest))
    for ring, link in ((0, 2), (1, 2), (0, 3), (1, 4)):
        if fcl.distance(hardware[ring], hardware[link]) > 1.0e-7:
            raise ValueError("R02 open bridge or hinge")
    weights = p["WEIGHTS_0"]
    if not np.all(weights[:, 0] == 1.0) or not np.all(p["JOINTS_0"][:, 0] == 4):
        raise ValueError("R02 frame is not rigid")
    p = actor.by_name("R02Strap")
    bag = actor.by_name("R02Bag")
    # The endpoints and bag are identically skinned. Their relative
    # positions are constant under that common, non-singular transform.
    for part in (p, bag):
        wide = (part["WEIGHTS_0"][:, :, None] * np.eye(joints)[part["JOINTS_0"]]).sum(1)
        if part is p:
            wide = wide[[0, 164, 165, -1]]
        if not np.allclose(wide[:, :3], [0.41, 0.0, 0.59], atol=1.0e-6):
            raise ValueError("R02 binding at anchor")
    from .hair import closest

    ends = p["POSITION"][[0, 164, 165, -1]] * 1000.0
    near, normal = closest(bag["POSITION"] * 1000.0, bag["indices"], ends)
    if np.any(np.sum((ends - near) * normal, axis=1) > -0.5):
        raise ValueError("R02 sling has an exposed end")


def test(actor, frames):
    from clearance import Rig
    from finish_mesh import unit

    from .motion import component, sweep

    attachments(actor)
    suit = "R02_casualsuit"
    strap = actor.by_name("R02Strap")
    layers = {
        "head": component(
            actor,
            "Skin",
            [7176, 2429],
            lambda v: (v[:, 1] > 1525) & (v[:, 1] < 1665) & (v[:, 2] < 48),
        ),
        "hair": component(actor, "CombedLocks", region=lambda v: v[:, 1] < 1650),
        "frame": component(actor, "R02Glasses"),
        "neck": component(actor, "Skin", 7176, lambda v: v[:, 1] < 1510),
        "shirt": component(actor, "Skin", 100),
        "lapel": component(actor, suit, 2016),
        "piping": component(actor, "R02_Piping"),
        "jacket": component(actor, suit, 4910),
        "pants": component(actor, suit, 3485, lambda v: v[:, 1] > 620),
        "hands": component(actor, "Skin", 1689),
        "bag": component(actor, "R02Bag"),
        "sling": component(actor, "R02Strap"),
        "span": component(
            actor,
            "R02Strap",
            region=lambda v: (np.arange(len(v)) % 165 >= 4) & (np.arange(len(v)) % 165 <= 160),
        ),
    }
    pairs = [
        ("frame", "head"),
        ("frame", "hair"),
        ("neck", "shirt"),
        ("neck", "lapel"),
        ("neck", "piping"),
        ("shirt", "lapel"),
        ("shirt", "piping"),
        ("shirt", "jacket"),
        ("sling", "lapel"),
        ("sling", "piping"),
        ("sling", "jacket"),
        ("sling", "hands"),
        ("bag", "hands"),
        ("bag", "jacket"),
        ("bag", "pants"),
        ("bag", "span"),
    ]

    def strain(m):
        v = Rig.skin(strap, m) * 1000.0
        a, b, c = v[strap["indices"]].transpose(1, 0, 2)
        n = unit(np.cross(b - a, c - a))
        cos = np.sum(n[1:] * n[:-1], axis=1)
        edges = np.linalg.norm(np.diff(v.reshape(2, 165, 3), axis=1), axis=-1)
        width = np.linalg.norm(v[:165] - v[165:], axis=-1)
        observed.append((cos.min(), edges.max(), width.min(), width.max()))

    observed = []
    sweep(actor, layers, pairs, frames, strain)
    cos, length, lo, hi = np.array(observed).T
    print(
        f"R02 adjacent face cosine {cos.min():.3f}, longest edge {length.max():.2f} mm, width {lo.min():.2f}..{hi.max():.2f} mm"
    )
    if cos.min() < 0.6 or length.max() > 15.0 or lo.min() < 25.0 or hi.max() > 42.0:
        raise ValueError("R02 folded or overstretched strap")
