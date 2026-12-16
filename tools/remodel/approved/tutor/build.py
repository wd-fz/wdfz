"""Rebuild X04 from the approved teacher, preserving material and clip slots."""

from pathlib import Path

import numpy as np
from meshutil import weld
from wraith import chart, sheen, throat

from . import complexion, flakes, gaze, specs

MODEL = Path("assets/campus/figures/otherworld/approved/teacher.glb")
SOURCE = "1c2519cf21abd23d84c091970d901c379daa985d5fcd2914314ed7030fc4178d"


def extract(a, work):
    face = a.parts[5]
    v, t, _ = weld(
        face["POSITION"][:4650].astype(float) * 1000.0, face["indices"][:8732].astype(int), 0.0002
    )
    if len(v) != 4392:
        raise ValueError("X04 source topology")
    eyes = a.parts[6]
    np.savez(
        work / "head.npz",
        v=v,
        t=t,
        eyes=eyes["POSITION"].astype(float) * 1000.0,
        f=eyes["indices"].astype(int),
    )


def portrait(a, d):
    def group(j, keys="vfu"):
        return [d[k + str(j)] for k in keys]

    chart.install(a.parts[5], d["v"], d["t"], d["uv"], d["norm"])
    f = a.parts[6]["indices"].astype(int)
    chart.install(a.parts[6], d["eyes"], f, chart.eyes(d["eyes"], f))
    q, s, uv = group(0)
    chart.install(a.parts[7], q, s, uv, flakes.normals(q, s))
    chart.install(a.parts[8], d["teeth"], d["tf"])
    frames, lenses = specs.groups()
    chart.install(a.parts[9], *specs.join(frames))
    chart.install(a.parts[10], *specs.join(lenses), np.vstack([e[2] for e in lenses]))
    specs.coat(a)
    complexion.paint(a, d["ao"], d["ring"])
    gaze.paint(a)
    sets = [group(i, "vf") for i in range(2, 6)]
    sheen.hair(a, group(1), sets, 11, (0.76, 0.56, 0.49), (0.53, 0.38, 0.37))
    origin = a.doc["nodes"][0]["extras"]
    origin.update(
        eye_midpoint=[-0.00234, 0.04571, -0.082],
        eye_half_spacing=0.0315,
        lip_midpoint=[-0.00104, -0.03012, -0.0978],
    )
    throat.pivot(a, 5, (0.0, -62.0, 22.0))


def outfit(a):
    from wraith import stitch

    from . import jacket, tailor

    fields = jacket.hands(a.parts[4])
    items = list(jacket.panel())
    marks, rim = tailor.details(items)
    tailor.fasten(a, items[0])
    sel = stitch.join(a.parts[0], items)
    tags = []
    for k, (v, *_) in enumerate(items):
        m = marks if k == 2 else np.zeros((len(v), 2))
        tags.append(np.c_[m, np.full(len(v), k)])
    return fields, np.vstack(tags)[sel], tailor.anchors(a, items, sel, rim)


def generate(source, work):
    import subprocess

    from finish_mesh import Finish
    from rotation_fit import budget_save
    from sculpt_cast import checked
    from wraith import dress, warp

    from . import details, stance, textiles

    a = checked(source / MODEL, SOURCE)
    extract(a, work)
    stance.pose(a)
    budget_save(a, work / "stride.glb")
    a = Finish(work / "stride.glb")
    hands, labels, motion = outfit(a)
    body = dress.uniform(a, 5, thread=1)
    np.savez(work / "cloth.npz", **body, **motion)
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
            str(Path(__file__).with_name("model.py")),
            "--",
            str(work),
        ],
        check=True,
    )
    with np.load(work / "visage.npz") as data:
        portrait(a, data)
    with np.load(work / "shade.npz") as data:
        warp.attach(a, data["v"], data["t"], data["pins"], 1, 0)
        ao = {k: data["ao"][body["ids"] == k] for k in (0, 3, 4)}
    details.paint(a, hands, ao)
    textiles.bake(a, labels, ao[0])
    output = work / MODEL.name
    budget_save(a, output)
    return output
