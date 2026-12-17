"""Rebuild the X06 watcher with the original eleven surface budgets."""

from pathlib import Path

import numpy as np
from meshutil import weld

MODEL = Path("assets/campus/figures/otherworld/approved/perimeter.glb")
SOURCE = "d0b35cca61ddb96b53b9ecbc30e2fb0d834ad5b7b3635b263f7b2843c8aeee13"
PIVOT = (0.0, -69.0, 14.0)


def extract(a, work):
    p = a.parts[4]
    v, t, _ = weld(
        p["POSITION"][:4652].astype(float) * 1000.0, p["indices"][:8732].astype(int), 0.0002
    )
    if len(v) != 4392:
        raise ValueError("X06 head topology")
    eye = a.parts[5]
    np.savez(
        work / "head.npz",
        v=v,
        t=t,
        eyes=eye["POSITION"].astype(float) * 1000.0,
        f=eye["indices"].astype(int),
    )


def portrait(a, d):
    from wraith import chart, sheen, throat

    from . import skin, stare

    def part(i, keys="vf"):
        return [d[k + str(i)] for k in keys]

    chart.install(a.parts[4], d["v"], d["t"], d["u"], d["n"])
    ef = a.parts[5]["indices"].astype(int)
    chart.install(a.parts[5], d["eyes"], ef, chart.eyes(d["eyes"], ef))
    for layer in range(2):
        chart.install(a.parts[6 + layer], *part(layer, "vfun"))
    stare.paint(a)
    skin.paint(a, d["ao"], d["ring"])
    sheen.hair(
        a,
        part(2, "vfu"),
        [part(i) for i in range(3, 7)],
        8,
        (0.884, 0.634, 0.597),
        (0.8, 0.617, 0.528),
    )
    a.doc["nodes"][0]["extras"].update(
        eye_midpoint=[0.0, 0.0454, -0.0874],
        eye_half_spacing=0.03175,
        lip_midpoint=[0.0007, -0.0312, -0.1027],
    )
    throat.pivot(a, 4, PIVOT)


def outfit(a, work):
    from wraith import dress

    from . import fray, grip, jacket, shoulder

    labels, items, index, rims = jacket.fit(a.parts[1])
    shoulder.shade(a)
    hands = grip.hands(a.parts[3])
    body = dress.uniform(a, 4)
    motion = fray.anchors(a, items, index, rims)
    np.savez(work / "cloth.npz", **body, **motion)
    return labels, hands, body["ids"]


def finish_body(a, work, data):
    from wraith import warp

    from . import cloth, finish

    labels, hands, ids = data
    with np.load(work / "shade.npz") as d:
        warp.attach(a, d["v"], d["t"], d["pins"])
        ao = {k: d["ao"][ids == k] for k in (1, 2, 3)}
    finish.paint(a, hands, ao)
    cloth.bake(a, labels, ao[1])


def generate(source, work):
    import subprocess

    from finish_mesh import Finish
    from rotation_fit import budget_save
    from sculpt_cast import checked

    from . import stance

    a = checked(source / MODEL, SOURCE)
    extract(a, work)
    stance.pose(a)
    budget_save(a, work / "stride.glb")
    a = Finish(work / "stride.glb")
    body = outfit(a, work)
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
    with np.load(work / "visage.npz") as d:
        portrait(a, d)
    finish_body(a, work, body)
    output = work / MODEL.name
    budget_save(a, output)
    return output
