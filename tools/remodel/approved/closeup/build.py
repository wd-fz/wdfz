"""Bind three X08 expressions and a reaching hand to the original cinematic skeletons."""

from pathlib import Path

import numpy as np
from echo import silk
from pane import rain
from rotation_fit import budget_save
from tutor import flakes
from wraith import chart

from . import paint, suit
from .jaw import hair


def bind(p, w=0.0):
    k = len(p["POSITION"])
    j = np.zeros((k, 4), np.uint8)
    j[:, 1] = 1
    wt = np.zeros((k, 4), np.float32)
    wt[:, 1] = w
    wt[:, 0] = 1.0 - wt[:, 1]
    p["JOINTS_0"] = j
    p["WEIGHTS_0"] = wt


def assemble(a, d, grin, ef):
    p = a.parts
    chart.install(p[0], d["v"], d["t"], d["u"], d["n"])
    bind(p[0], d["w"])
    chart.install(p[1], d["chips"], d["cf"], d["cu"], flakes.normals(d["chips"], d["cf"]))
    bind(p[1])

    def group(i):
        return hair(grin["v" + str(i)]), grin["f" + str(i)]

    silk.crown(a, *group(1), grin["u1"], 2)
    silk.locks(a, [group(i) for i in range(2, 5)], [group(i) for i in range(5, 9)], 3)
    q, t, u, n = rain.gather([(grin["v" + str(i)], grin["f" + str(i)]) for i in range(9, 13)])
    chart.install(p[4], hair(q), t, u, n)
    for i in [2, 3, 4]:
        bind(p[i])
    eyes = d["eyes"]
    uv = chart.eyes(eyes, ef)
    for i, sign in [(5, -1), (6, 1)]:
        ok = eyes[:, 0] * sign > 0.0
        f = (np.cumsum(ok) - 1)[ef[ok[ef].all(1)]]
        o = np.array(a.doc["nodes"][i]["translation"]) * 1000.0
        chart.install(p[i], eyes[ok] - o, f, uv[ok])
    if a.role != "mouthless":
        chart.install(p[7], d["jaw"], d["jf"])
        bind(p[7], np.repeat([0.0, 0.78], 264))
    v, t, u, n, attrs = suit.collar()
    chart.install(p[-1], v, t, u, n)
    paint.fabric(a, attrs)
    paint.paint(a, d)


BASE = Path("assets/campus/figures/otherworld/approved")
SOURCES = {
    "mouthless": "748a8c8b1169a2cb92824d4c2bec7d4581b465909add8856dd6e9e14699205f2",
    "wide": "b759a1fb4e963c90cff077e1f1de3de147b131da9b15d13379e6fa8fa33a1e5e",
    "offset": "16e9e91348cd2d41281bcf6eb074c0e55d7e3ce84dd08d2d8a9a4ff85ffdf635",
    "hand": "d29a46cd59f270cdbb81946ad43eb60de01419709a8edd8ea993baffb47e9bfb",
}


def generate(source, work):
    import subprocess

    from echo.build import extract
    from pane.build import ROLES
    from sculpt_cast import checked

    from . import atlas, cuff, digits

    extract(checked(source / ROLES[0].model, ROLES[0].source), work)
    actors = {name: checked(source / BASE / (name + ".glb"), sha) for name, sha in SOURCES.items()}
    hand = actors["hand"]
    v, f = digits.skin(hand)
    nail = hand.parts[1]
    np.savez(
        work / "knuckles.npz",
        v=v,
        f=f,
        nail=nail["POSITION"].astype(float) * 1e3,
        t=nail["indices"].astype(int),
    )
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
    with np.load(work / "grin.npz") as d, np.load(work / "head.npz") as head:
        for name, actor in actors.items():
            if name == "hand":
                with np.load(work / "beds.npz") as beds:
                    digits.nails(actor, beds)
                cuff.dress(actor)
                atlas.finish(actor)
            else:
                with np.load(work / (name + ".npz")) as model:
                    assemble(actor, model, d, head["f"])
            budget_save(actor, work / (name + ".glb"))
