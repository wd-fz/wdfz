"""Blender worker. Fit the moving shell and bake occlusion in bind space."""

import sys
from pathlib import Path

import numpy as np


def model(data):
    from pupils.shape import repair

    from faculty import face, hair, lapels, tailoring

    p = face.fit(data)
    scalp = data["cap"]
    f = data["cap_t"]
    p["cap"] = hair.scalp(hair.turn(scalp, f), scalp, f, p["v"], data["t"])
    p["hair"], p["shade"] = hair.comb(p["cap"], f, p["v"], data["t"])
    t = data["coat_t"]
    shirt = tailoring.band(data, p["v"])
    jacket = tailoring.folded(tailoring.press(shirt, t), t)
    jacket = repair(data["coat"], t, jacket, 0.232)
    jacket[data["ct"]] = p["v"][data["ring"]]
    jacket = lapels.press(tailoring.drape(jacket, t), t, data["ct"])
    p["coat"] = lapels.buttons(jacket, t, data["coat"])
    p["v"] = face.form(p["v"], data["t"], data["ring"])
    if not np.array_equal(p["coat"][data["ct"]], p["v"][data["ring"]]):
        raise ValueError("collar split")
    return p


def ambient(d, p, keys):
    from meshutil import vertex_normals
    from portrait.sculpt import occlusion

    vertices = []
    faces = []
    for key in keys:
        faces.append(d[key + "_t" if key != "v" else "t"] + sum(map(len, vertices)))
        vertices.append(p.get(key, d[key]))
    v = np.vstack(vertices)
    t = np.vstack(faces)
    return occlusion(v, t, vertex_normals(v, t), False)


def main():
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    source = Path(sys.argv[-1])
    with np.load(source) as file:
        d = dict(file)
    p = model(d)
    p["face_ao"] = ambient(d, p, ["v", "eyes", "cap"])[: len(p["v"])]
    p["cloth_ao"] = ambient(d, p, ["coat", "pants", "shoes", "socks", "laces", "hands", "v"])
    np.savez(source.with_suffix(".finish.npz"), **p)


if __name__ == "__main__":
    main()
