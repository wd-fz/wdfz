"""R03. Independently replay the allowed rig edits against the signed-off source.

Use original positions for the winding check. Only the watch has a
different index buffer, so verify that piece in full, per attribute.
"""

import subprocess
from pathlib import Path

import numpy as np
from check_rotations import compare
from finish_mesh import Finish

from . import plumes, qiao, qiao_motion, sportswear, watch


def binding(ref, source, result, work):
    if result.stat().st_size > source.stat().st_size:
        raise ValueError("R03 file budget")
    job = work / "garment.npz"
    output = work / "draped.npz"
    np.savez(job, **sportswear.prepare(ref))
    subprocess.run(
        [
            "blender",
            "--background",
            "--factory-startup",
            "--python-exit-code",
            "1",
            "--python",
            str(Path(__file__).with_name("drape.py")),
            "--",
            str(job),
            str(output),
        ],
        check=True,
    )
    model = Finish(source)
    with np.load(output) as replay:
        qiao.dress(model, replay)
    plumes.binding(model)
    from . import check_posture

    qiao_motion.retarget(model)
    check_posture.replay(ref, model, Finish(result), "qiao")
    for name in ("CombedLocks", "R03Ponytail"):
        part = model.by_name(name)
        n = len(model.doc["skins"][0]["joints"])
        w = part["WEIGHTS_0"]
        if (
            w.min() < 0.0
            or not np.allclose(w.sum(axis=1), 1.0, atol=1e-6, rtol=0.0)
            or part["JOINTS_0"].max() >= n
        ):
            raise ValueError("invalid R03 skinning")
        for key in ("JOINTS_0", "WEIGHTS_0"):
            ref.by_name(name)[key][:] = part[key]
    watch.fit(ref)
    out = Finish(result)
    old = ref.by_name("CampusCloth")
    for key, values in old.items():
        if not np.array_equal(values, out.by_name("CampusCloth")[key]):
            raise ValueError(f"R03 watch {key}")
    neckline(Finish(source), out)
    template = work / "qiao-replay.glb"
    ref.save(template)
    surfaces, triangles, _, size = compare(template, result)
    return surfaces, triangles, source.stat().st_size, size


def test(actor, frames):
    from .motion import component, sweep

    suit = "R03_casualsuit"
    layers = {
        "strands": component(actor, "CombedLocks", region=lambda v: plumes.mask(len(v))),
        "nape": component(actor, "Skin", 8266, lambda v: v[:, 1] < 1610.0),
        "watch": component(actor, "CampusCloth"),
        "arms": component(actor, "Skin", 2049),
        "left": component(actor, "Skin", 2049, lambda v: v[:, 0] > 0.0),
        "right": component(actor, "Skin", 2049, lambda v: v[:, 0] < 0.0),
        "head": component(actor, "Skin", 8266, lambda v: (v[:, 1] > 1420) & (v[:, 2] > -15)),
        "neck": component(actor, "Skin", 8266, lambda v: v[:, 1] < 1510.0),
        "shirt": component(actor, suit, 5148),
        "pants": component(actor, suit, 3485),
        "tail": component(actor, "R03Ponytail", region=lambda v: v[:, 1] < 1586.0),
        "tip": component(actor, "R03Ponytail", region=lambda v: v[:, 1] < 1510.0),
        "shoes": component(actor, suit, 653),
        "socks": component(actor, suit, 144),
        "left_foot": component(actor, suit, [653, 144], lambda v: v[:, 0] > 0.0),
        "right_foot": component(actor, suit, [653, 144], lambda v: v[:, 0] < 0.0),
    }
    pairs = [
        ("strands", "nape"),
        ("strands", "shirt"),
        ("watch", "arms"),
        ("left", "right"),
        ("watch", "pants"),
        ("watch", "shirt"),
        ("tail", "head"),
        ("tip", "neck"),
        ("tip", "shirt"),
        ("shirt", "pants"),
        ("shirt", "arms"),
        ("pants", "arms"),
        ("pants", "shoes"),
        ("pants", "socks"),
        ("shoes", "socks"),
        ("left_foot", "right_foot"),
    ]
    matrices = []
    depths = []

    def extra(pose):
        matrices.append(pose)
        depths.append(anchors(layers["strands"], pose, actor))

    sweep(actor, layers, pairs, frames, extra)
    if not np.isfinite(depths).all() or min(depths) < 0.4:
        raise ValueError("R03 detached wisp")
    print(
        f"R03 {len(plumes.STRIPS)} hair ribbons, shallowest root {min(depths):.3f} mm below surface"
    )

    from . import crew, folds

    rib = crew.tags(actor)[:, 0] > 0.5
    regions = {name: layers[name] for name in ("shirt", "pants", "arms", "shoes", "socks")}
    regions.update(
        {
            "pony": component(actor, "R03Ponytail"),
            "collar": component(actor, "Skin", region=lambda _: rib),
            "face": component(actor, "Skin", 8266, lambda _: ~rib),
        }
    )
    folds.inspect(regions, np.stack(matrices))
    sidestep(actor, layers, frames)


def sidestep(actor, layers, frames):
    # In the old lateral step the fingertips cut through the trouser
    # leg at 38% to 39.5%. A sweep of 41 phases can miss it completely.
    from .motion import Rig, fcl

    rig = Rig(actor.g)
    clip = next(c for c in actor.doc["animations"] if c["name"] == "right_loop")
    count = max(201, frames)
    minimum = np.inf
    for progress in np.linspace(0.0, 1.0, count):
        m = rig.pose(clip, progress)
        d = 1000.0 * fcl.distance(layers["arms"].posed(m), layers["pants"].posed(m))
        if not np.isfinite(d) or d < 1.0:
            raise ValueError(f"R03 close sidestep at {progress}: {d} mm")
        minimum = min(minimum, d)
    print(f"R03 sidestep {count} poses: hand/trousers min {minimum:.3f} mm")


def neckline(model, out):
    """Both uneven polygon loops share a polyline and a skin transform."""
    from . import crew

    loops = {}
    for name, p, mask, back, v, t, _, e in crew.layers(model):
        arm = out.by_name(p["material"])
        weights = arm["WEIGHTS_0"][mask]
        joints = arm["JOINTS_0"][mask]
        w = np.sum(weights[:, :, None] * np.eye(23)[joints], axis=1)
        desired = np.zeros(23)
        desired[[2, 3]] = [0.66, 0.34]
        if not np.allclose(w[np.isin(back, e)], desired, rtol=0.0, atol=1.0e-6):
            raise ValueError("R03 open collar in pose")
        q = np.zeros_like(v)
        q[back] = arm["POSITION"][mask].astype(float) * 1000.0
        if not np.array_equal(q[back], arm["POSITION"][mask].astype(float) * 1000.0):
            raise ValueError("R03 split UV seam")
        if name == "band":
            strip = q[crew.stations(v)]
            loops["inner"] = strip[:, -1]
            loops["outer"] = strip[:, 0]
        else:
            loops[name] = q[crew.rail(v, e, t)]

    def gap(x, y):
        edge = np.roll(y, -1, axis=0) - y
        delta = x[:, None] - y
        h = np.clip((delta * edge).sum(-1) / (edge * edge).sum(-1), 0, 1)
        return np.linalg.norm(delta - h[:, :, None] * edge, axis=2).min(1).max()

    for a, b in (("neck", "inner"), ("shirt", "outer")):
        x, y = loops[a], loops[b]
        d = max(gap(x, y), gap(y, x))
        print(f"R03 {a}/{b} gap: {d:.6f} mm")
        if d > 0.0004:
            raise ValueError("R03 open neck ring")


def anchors(layer, pose, actor):
    from clearance import Rig

    from .hair import closest

    tail = actor.by_name("R03Ponytail")
    v = Rig.skin(tail, pose) * 1.0e3
    roots = Rig.skin(layer.part, pose).reshape(-1, 13, 3, 3)[:, 0, 1] * 1000.0
    near, normal = closest(v, tail["indices"], roots)
    return ((near - roots) * normal).sum(1).min()
