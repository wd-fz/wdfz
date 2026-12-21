"""X07, the girl behind the pane and her second reflection."""

from pathlib import Path

import numpy as np
from echo import silk
from tutor import flakes
from wraith import chart, throat
from wraith.verify import Layout

from . import rain, silver

MODEL = Path("assets/campus/figures/otherworld/approved/x07.glb")
ROLES = (
    Layout(MODEL, "39e791b3d57235cf6f633718bc4e32c0a865c84d0e7716b319fdd57ce20e2b24", 4, 2),
    Layout(
        MODEL.with_name("x07b.glb"),
        "610724c282eeeb9f47f8ded493ccf82bb24ee5cff949f2b84176012328f6559d",
        4,
        2,
    ),
)
PIVOT = np.array([0.0, -55.0, 16.0])


def portrait(a, d, laughing):
    def group(i, keys="vf"):
        return [d[k + str(i)] for k in keys]

    chart.install(a.parts[4], d["v"], d["t"], d["u"], d["n"])
    f = a.parts[5]["indices"].astype(int)
    chart.install(a.parts[5], d["eyes"], f, chart.eyes(d["eyes"], f))
    q, t, u = group(0, "vfu")
    chart.install(a.parts[6], q, t, u, flakes.normals(q, t))
    if laughing:
        chart.install(a.parts[7], d["jaw"], d["jf"])
    silver.paint(a, d, laughing)
    start = 7 + int(laughing)
    silk.crown(a, *group(1, "vfu"), start)
    silk.locks(a, [group(i) for i in range(2, 5)], [group(i) for i in range(5, 9)], start + 1)
    chart.install(a.parts[start + 2], *rain.gather([group(i) for i in range(9, 13)]))
    a.doc["nodes"][0]["extras"].update(
        eye_midpoint=[0.0, 0.03742, -0.0824],
        eye_half_spacing=0.03148,
        lip_midpoint=[0.00024, -0.03158, -0.1004],
    )
    throat.pivot(a, 4, PIVOT)


def outfit(a, work):
    from wraith import dress

    from . import jacket, pulled, touch

    fields = touch.fit(a.parts[3])
    labels, items, sel, rims = jacket.fit(a.parts[0])
    parts = dress.uniform(a, 4, thread=1)
    d = pulled.pins(a, items, sel, rims)
    np.savez(work / "cloth.npz", **parts, **d)
    return labels, fields, parts["ids"]


def dress(a, work, details):
    from wraith import warp

    from . import raincoat

    labels, fields, ids = details
    with np.load(work / "shade.npz") as d:
        warp.attach(a, d["v"], d["t"], d["pins"], 1, 0)
        ao = {i: d["ao"][ids == i] for i in (0, 2, 3)}
    raincoat.bake(a, fields, labels, ao)


def generate(source, work):
    import subprocess

    from echo import build as student
    from echo import step
    from finish_mesh import Finish
    from rotation_fit import budget_save
    from sculpt_cast import checked

    from . import touch

    result = []
    for i, spec in enumerate(ROLES):
        a = checked(source / spec.model, spec.source)
        if not i:
            student.extract(a, work)
        step.pose(a)
        touch.anchors(a)
        budget_save(a, work / "stride.glb")
        a = Finish(work / "stride.glb")
        details = outfit(a, work)
        if not i:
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
        with np.load(work / ("grin.npz" if i else "still.npz")) as d:
            portrait(a, d, bool(i))
        dress(a, work, details)
        result.append(work / spec.model.name)
        budget_save(a, result[-1])
    return result
