"""X05. Share the portrait between the standing and seated classmates."""

from pathlib import Path

import numpy as np
from meshutil import weld
from tutor import flakes
from wraith import chart, throat

from . import gaze, pendant, pigment, poise, silk, slouch

MODEL = Path("assets/campus/figures/otherworld/approved/person.glb")
SOURCE = "9589a33fc4ea8c36f3200b92b3ea7357ab778e8e489cf09409f29c48ee14748f"
SEAT = MODEL.with_name("sit.glb")
SEATED = "34833f6c30e1ead449abe4dddde3abb12e4b60aea2283b47fda437ee075d507b"
PIVOT = np.array([0.0, -55.0, 16.0])


def extract(a, work):
    p = a.parts[4]
    v, t, _ = weld(
        p["POSITION"][:4648].astype(float) * 1000.0, p["indices"][:8732].astype(int), 0.0002
    )
    if len(v) != 4392:
        raise ValueError("X05 source topology")
    eyes = a.parts[5]
    np.savez(
        work / "head.npz",
        v=v,
        t=t,
        eyes=eyes["POSITION"].astype(float) * 1000.0,
        f=eyes["indices"].astype(int),
    )


def portrait(a, data, seated):
    def group(j, keys="vf"):
        return [data[k + str(j)] for k in keys]

    chart.install(a.parts[4], data["v"], data["t"], data["u"], data["n"])
    f = a.parts[5]["indices"].astype(int)
    chart.install(a.parts[5], data["eyes"], f, chart.eyes(data["eyes"], f))
    q, t, u = group(0, "vfu")
    chart.install(a.parts[6], q, t, u, flakes.normals(q, t))
    chart.install(a.parts[7], data["jaw"], data["jf"])
    gaze.paint(a)
    pigment.paint(a, data["ao"], data["ring"], data["shade"])
    silk.crown(a, *group(1, "vfu"))
    silk.locks(a, [group(i) for i in range(2, 5)], [group(i) for i in range(5, 9)])
    origin = a.doc["nodes"][0]["extras"]
    origin.update(
        eye_midpoint=[0.0, 0.03742, -0.0824],
        eye_half_spacing=0.03148,
        lip_midpoint=[-0.0011, -0.0317, -0.0971],
    )
    if seated:
        face = next(n for n in a.doc["nodes"] if n["name"] == "Visage")
        shift = PIVOT * 0.001
        anchor = np.array(face["translation"]) + shift
        face["translation"] = (slouch.forward(anchor[None] * 1e3)[0] * 0.001).tolist()
        for key in ["eye_midpoint", "lip_midpoint"]:
            origin[key] = (np.array(origin[key]) - shift).tolist()
        for p in a.parts[4:10]:
            p["POSITION"] = (p["POSITION"] - shift).astype("f")
    else:
        throat.pivot(a, 4, PIVOT)
    pendant.install(a, [group(i) for i in range(9, 13)], seated, PIVOT)
    poise.bow(a, seated)


def generate(source, work):
    import subprocess

    from finish_mesh import Finish
    from hollow.glaze import material
    from rotation_fit import budget_save
    from sculpt_cast import checked
    from wraith import dress, warp

    from . import cloth, finish, pulled, seat, step, tracksuit, uniform

    a = checked(source / MODEL, SOURCE)
    b = checked(source / SEAT, SEATED)
    extract(a, work)
    step.pose(a)
    budget_save(a, work / "stride.glb")
    a = Finish(work / "stride.glb")
    fields = tracksuit.hands(a.parts[3])
    labels, items, sel, rims = uniform.join(a.parts[1])
    seat.place(a, b, items, sel)
    parts = dress.uniform(a, 4, thread=0)
    d = pulled.prepare(a, b, items, sel, rims)
    np.savez(work / "cloth.npz", **parts, **d)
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
        portrait(a, data, False)
        portrait(b, data, True)
    with np.load(work / "standing.npz") as data:
        warp.attach(a, data["v"], data["t"], data["pins"])
        ao = {k: data["ao"][parts["ids"] == k] for k in (1, 2, 3)}
    with np.load(work / "seated.npz") as data:
        chart.install(b.parts[0], data["v"], data["t"])
    finish.paint(a, fields, ao)
    cloth.bake(a, labels, ao[1])
    # Bake once on the undistorted pattern. Both poses retain their own
    # meshes and poses, with the same six small material sheets.
    for i in range(4, 10):
        b.changes[b.doc["images"][i]["bufferView"]] = a.changes[a.doc["images"][i]["bufferView"]]
    for i in range(4):
        material(b, i).update(material(a, i))
    out = work / MODEL.name, work / SEAT.name
    budget_save(a, out[0])
    budget_save(b, out[1])
    return out
