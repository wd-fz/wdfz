"""Rebuild the X01 patroller from the previous release. All fitting units are mm."""

import subprocess
from pathlib import Path

import numpy as np
from finish_mesh import Finish
from meshutil import vertex_normals, weld
from rotation_fit import budget_save
from sculpt_cast import checked

from . import chart, dress, oxford, stride, throat, warp

MODEL = Path("assets/campus/figures/otherworld/approved/patroller.glb")
SOURCE = "2d06777c515c0bbb8b8dadbc8a703c5aa82229f62880d7613dd1ae5c5c67f7ac"


def extract(a, work):
    # The source combines six flat bandage shells and a head in one material.
    p = a.parts[8]
    q = p["POSITION"][:4654].astype(float) * 1000.0
    f = p["indices"][:8732].astype(int)
    v, t, _ = weld(q, f, tol=0.0002)
    if len(v) != 4392:
        raise ValueError("skin topology")
    eye = a.parts[9]
    np.savez(
        work / "head.npz",
        v=v,
        t=t,
        eyes=eye["POSITION"].astype(float) * 1000.0,
        f=eye["indices"].astype(int),
    )


def portrait(a, d):
    from . import ink, sheen

    def group(i, fields=("v", "t")):
        return [d[k + str(i)] for k in fields]

    v = d["v"]
    t = d["t"]
    skin = int(d["skin"])
    chart.install(a.parts[8], v, t, d["uv"], d["norm"])
    f = a.parts[9]["indices"].astype(int)
    chart.install(a.parts[9], d["eyes"], f, chart.eyes(d["eyes"], f))
    chart.install(a.parts[10], *group(0))
    chart.install(a.parts[11], d["enamel"], d["ef"])
    chart.install(a.parts[12], *group(1))
    ink.paint(a, d["ao"], skin)
    sheen.hair(a, group(2, ("v", "t", "uv")), [group(i) for i in range(3, 7)])
    p = a.parts[8]
    bind = p["POSITION"].astype(float) * 1000.0
    bind[:skin] = throat.neck(bind[:skin])
    u, g, b = weld(bind, t, tol=0.0002)
    chart.install(p, bind, t, p["TEXCOORD_0"].astype(float), vertex_normals(u, g)[b])
    throat.pivot(a)


def generate(source, work):
    from . import broadcloth, patina

    a = checked(source / MODEL, SOURCE)
    extract(a, work)
    oxford.install(a.parts[6])
    stride.fit(a)
    stride.settle(a)
    # Reload just the changed motion streams before posing the loose threads.
    staging = work / "stride.glb"
    budget_save(a, staging)
    a = Finish(staging)
    tags, panels, edges = dress.outfit(a)
    mesh = dress.uniform(a)
    np.savez(work / "cloth.npz", **mesh, **warp.pins(a, panels, edges))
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
    with np.load(work / "portrait.npz") as d:
        portrait(a, d)
    with np.load(work / "shade.npz") as d:
        warp.attach(a, d["v"], d["t"], d["pins"])
        ao = d["ao"]
    patina.shoes(a, ao[mesh["ids"] == 6])
    patina.hands(a, tags["hands"], ao[mesh["ids"] == 7])
    broadcloth.bake(a, tags["wool"], ao[mesh["ids"] == 1])
    output = work / MODEL.name
    budget_save(a, output)
    return output
