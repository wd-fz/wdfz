"""Fitting stages for the garage shadow. All dimensions below are in mm."""

import subprocess
from pathlib import Path

import numpy as np
from finish_mesh import Finish
from meshutil import weld
from rotation_fit import budget_save
from sculpt_cast import checked
from wraith import chart, dress, sheen, stitch, stride, warp

from . import (
    ash,
    boot,
    buttons,
    finish,
    fist,
    glaze,
    rest,
    rip,
    sateen,
    tailor,
    threads,
    trench,
    trim,
)

MODEL = Path("assets/campus/figures/otherworld/approved/roam.glb")
SOURCE = "77623af8a20adf6fe56e8fbc1ab69c3df3832c0d8f8677a1f7329aae58cc490a"


def extract(a, work):
    # Parts 4 and 5 have identical names but separate texture indices.
    face = a.parts[5]
    raw = face["POSITION"][:4654].astype(float) * 1000.0
    f = face["indices"][:8732].astype(int)
    v, t, _ = weld(raw, f, 0.0002)
    if len(v) != 4392:
        raise ValueError("X02 head topology")
    eye = a.parts[6]
    np.savez(
        work / "head.npz",
        v=v,
        t=t,
        eyes=eye["POSITION"].astype(float) * 1000.0,
        f=eye["indices"].astype(int),
    )


def portrait(a, d):
    def group(j, keys=("v", "f", "u")):
        return [d[k + str(j)] for k in keys]

    chart.install(a.parts[5], d["v"], d["t"], d["uv"], d["norm"])
    f = a.parts[6]["indices"].astype(int)
    chart.install(a.parts[6], d["eyes"], f, chart.eyes(d["eyes"], f))
    chart.install(a.parts[11], d["teeth"], d["tf"])
    chart.install(a.parts[7], *group(0))
    ash.paint(a, d["ao"], d["ring"])
    glaze.paint(a)
    locks = [group(i, ("v", "f")) for i in range(2, 6)]
    sheen.hair(a, group(1), locks, 8, (0.77, 0.573, 0.62), (0.55, 0.37, 0.42))


def outfit(a):
    fields = fist.install(a.parts[4])
    items = list(trench.pieces()) + list(tailor.inside()) + list(tailor.facings())
    items += list(trim.pockets(items[0]))
    items += list(trim.cuffs(items[1:3])) + list(trim.epaulettes(items[:3]))
    items += list(trim.shirtcuffs())
    studs = list(buttons.pieces(items))
    rest.lower(a.parts[4], items, studs)
    stitch.join(a.parts[2], studs)
    items[0], marks, pins = rip.open_seam(items[0])
    selected = stitch.join(a.parts[1], items)
    tags = np.concatenate([np.full(len(v), i) for i, (v, *_) in enumerate(items)])
    detail = np.zeros((len(tags), 2))
    detail[: len(marks)] = marks
    labels = np.c_[detail, tags][selected]
    return fields, labels, threads.attach_points(a, selected, pins)


def generate(source, work):
    a = checked(source / MODEL, SOURCE)
    extract(a, work)
    boot.install(a.parts[3])
    stride.fit(a, 3, 918.0, 1.15)
    stride.settle(a, 0.65, 0.83, 5.0)
    # Re-read the edited joint channels for cloth clearance during the stride.
    budget_save(a, work / "stride.glb")
    a = Finish(work / "stride.glb")
    hands, labels, motion = outfit(a)
    body = dress.uniform(a, 5)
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
    tailor.neck(a)
    with np.load(work / "shade.npz") as d:
        warp.attach(a, d["v"], d["t"], d["pins"])
        occlusion = {k: d["ao"][body["ids"] == k] for k in (1, 3, 4)}
    finish.paint(a, hands, occlusion)
    sateen.bake(a, labels, occlusion[1])
    output = work / MODEL.name
    budget_save(a, output)
    return output
