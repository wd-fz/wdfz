"""Assemble X03 on the existing 23-joint corridor rig."""

import subprocess
from pathlib import Path

import numpy as np
from finish_mesh import Finish
from rotation_fit import budget_save
from scipy.spatial.transform import Rotation
from sculpt_cast import checked
from wraith import chart, dress, sheen, warp

from . import details, pigment, stance, textiles

MODEL = Path("assets/campus/figures/otherworld/approved/corridor.glb")
SOURCE = "dc79bffaae29eae4723b39c74e69644198b60c695e25086ffc1759a5f98a52cf"


def portrait(a, d):
    def group(j, keys="vfu"):
        return [d[k + str(j)] for k in keys]

    chart.install(a.parts[5], d["v"], d["t"], d["uv"], d["norm"])
    chart.install(a.parts[6], d["tips"], d["fi"])
    pigment.paint(a, d["ao"])
    locks = [group(j, "vf") for j in range(1, 5)]
    sheen.hair(a, group(0), locks, 7, (0.799, 0.595, 0.549), (0.586, 0.411, 0.374))
    lower(a)


def lower(a):
    # The corridor idle has no additional pitch at runtime. Build the
    # bowed silhouette into the portrait so the same pose is retained
    # in stationary and walking copies, including the flat silhouette.
    turn = Rotation.from_euler("X", -8.4, degrees=True)

    def transform(v):
        return turn.apply(v) * 0.966 + [0.0, -12.0, 5.0]

    for p in a.parts[5:]:
        p["POSITION"] = transform(p["POSITION"] * 1000.0) * 0.001
        for key in ["NORMAL", "TANGENT"]:
            if key in p:
                p[key][:, :3] = turn.apply(p[key][:, :3])
    hints = a.doc["nodes"][0]["extras"]
    for key in ["eye_midpoint", "lip_midpoint"]:
        hints[key] = (transform(np.array(hints[key]) * 1000.0) * 0.001).tolist()


def outfit(a):
    from wraith import stitch

    from . import collar, fingers, horn, knit, ravel, shirt, worsted

    fields = fingers.fit(a.parts[4])
    items = list(knit.body())
    items.append(shirt.front(items[0]))
    items.append(collar.stand(items[0], items[3]))
    items.extend(collar.points(items[4], sign) for sign in [1, -1])
    items.extend(worsted.pieces())
    items.append(shirt.cuff())
    items.append(shirt.tail(items[0]))
    horn.fasten(a, items)
    items[2], marks, rim = ravel.open_shoulder(items[2])
    sel = stitch.join(a.parts[0], items)
    tags = []
    for j, (v, *_) in enumerate(items):
        m = marks if j == 2 else np.zeros((len(v), 2))
        tags.append(np.c_[m, np.full(len(v), j)])
    return fields, np.vstack(tags)[sel], ravel.anchors(a, items, sel, rim)


def generate(source, work):
    a = checked(source / MODEL, SOURCE)
    stance.pose(a)
    # Re-read the edited joint channels for cloth clearance during the stride.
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
    with np.load(work / "visage.npz") as d:
        portrait(a, d)
    with np.load(work / "shade.npz") as d:
        warp.attach(a, d["v"], d["t"], d["pins"], 1, 0)
        occlusion = {k: d["ao"][body["ids"] == k] for k in (0, 3, 4)}
    details.paint(a, hands, occlusion)
    textiles.bake(a, labels, occlusion[0])
    output = work / MODEL.name
    budget_save(a, output)
    return output
