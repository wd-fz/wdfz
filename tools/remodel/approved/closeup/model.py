"""Build the three X08 close-ups from the X07 head topology in Blender."""

import sys
from pathlib import Path

import numpy as np


def shape(work, role, d):
    from echo.shadow import shade
    from echo.shape import shading
    from meshutil import vertex_normals, weld
    from portrait.sculpt import occlusion
    from pupils.shape import improve
    from tutor import flakes

    from closeup.jaw import field, hair, head

    v, t, u, w, r = head(d, role)
    q, f, idx = weld(v, t, 0.0002)
    from pupils.shape import bell, ease, gentle, repair

    x, y, z = q.T.copy()
    band = bell(y, -48.0, 32.0) * ease((abs(x) - 27.0) / 14.0) * ease((-z - 6.0) / 24.0)
    source = q.copy()
    gentle(f, q, 0.77 * band, 17, 0.61, 0.047)
    q = repair(source, f, q, 0.23)
    # Spread the pull over the tissue either side of the opening.
    from pupils.shape import avg

    x, y, z = q.T
    flexion = (
        ease((abs(x) - 18.0) / 13.0)
        * ease((-z - 47.0) / 22.0)
        * ease((y + 63.0) / 17.0)
        * ease((-y + 5.0) / 16.0)
    )
    val = np.zeros(len(q))
    val[idx] = w
    adj = avg(f, len(q))
    for _ in range(4):
        val += 0.73 * flexion * (adj @ val - val)
    w = val[idx]
    n = vertex_normals(q, f)[idx]
    v = q[idx]
    normals = shading(v, t, n, r)
    ao = occlusion(v, t, n, False)
    eyes = field(d["eyes"], role)
    # Flakes are placed on top of the seal, the corners and the damaged
    # cheek respectively. The rigid part of the face carries the chips.
    sites = {
        "mouthless": [
            (9, 72, 2.7, 2.16, 0.12),
            (13, 76, 2.21, 1.66, -0.1),
            (-12, 88, 1.64, 2.63, 0.63),
            (-43, 11, 1.55, 1.83, 1.2),
            (-50, 5.1, 1.91, 1.83, 2.11),
            (39, 5, 1.61, 2.0, -0.25),
            (51, 13, 1.63, 1.27, 1.02),
            (-9, -48, 2.06, 1.6, 0.39),
            (2, -53, 1.29, 2.03, 0.69),
            (22, -22, 1.62, 1.22, 0.12),
            (-31, -21, 1.22, 1.8, 0.86),
            (-24, -29, 2.16, 2.01, 0.53),
        ],
        "wide": [
            (-43.0, -6.0, 2.14, 2.31, 0.2),
            (-47.0, -3.0, 1.08, 1.61, 0.3),
            (-45.0, 1.0, 1.72, 1.33, 1.02),
            (43.0, -4.0, 1.84, 2.13, 0.41),
            (48.0, -1.0, 1.25, 1.66, -0.2),
            (52.0, 6.0, 1.42, 1.9, 0.41),
            (-26.0, 63.0, 1.61, 1.56, 0.47),
        ],
        "offset": [
            (-44.0, 5.0, 1.91, 1.63, 0.21),
            (-48.0, 12.0, 3.56, 2.64, -0.61),
            (-45.0, 16.0, 1.38, 1.32, 0.03),
            (-51.0, 6.0, 1.81, 1.41, 0.71),
            (-48.0, -3.0, 2.51, 2.11, 1.43),
            (-42.0, -9.0, 2.38, 2.19, 0.31),
            (39.0, 9.0, 2.27, 1.87, 0.52),
            (44.0, 6.0, 1.42, 1.31, -0.61),
            (22.0, 69.0, 2.11, 1.12, 0.32),
        ],
    }
    chips, cf, cu = flakes.scatter(v, t, sites[role])
    chips = improve(chips, cf, chips.copy(), 0.23)
    for group in chips.reshape(-1, 14, 3):
        group[:, 2] -= 0.34
    hairparts = [(hair(d["v" + str(i)]), d["f" + str(i)]) for i in range(1, 9)]
    shadow = shade(v, n, hairparts)
    jaw = field(d["jaw"], role)
    if role == "offset":
        teeth = jaw.reshape(16, 33, 3)
        centre = teeth.mean(1)[:, None, :]
        teeth[:] = centre + (teeth - centre) * [1.0, 0.902, 1.0]
    return dict(
        v=v,
        t=t,
        u=u,
        n=normals,
        w=w,
        ring=r,
        ao=ao,
        shade=shadow,
        eyes=eyes,
        chips=chips,
        cf=cf,
        cu=cu,
        jaw=jaw,
        jf=d["jf"],
    )


if __name__ == "__main__":
    work = Path(sys.argv[-1])
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from pane import model

    from closeup import tips

    model.sculpt(work, True)
    with np.load(work / "knuckles.npz") as s:
        out = tips.fit(s["v"], s["f"], s["nail"], s["t"])
        np.savez(work / "beds.npz", **dict(zip(["v", "f", "u", "contacts", "normals"], out)))
    with np.load(work / "grin.npz") as d:
        for role in ["mouthless", "wide", "offset"]:
            result = shape(work, role, d)
            np.savez(work / (role + ".npz"), **result)
