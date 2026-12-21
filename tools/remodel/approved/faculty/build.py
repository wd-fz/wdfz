"""Convert between Blender's welded surfaces and the approved skinned GLB."""

import subprocess
from pathlib import Path

import numpy as np
from clearance import Rig
from meshutil import vertex_normals
from portrait.landmarks import landmarks
from portrait.sportswear import surface
from pupils.parts import piece
from rotation_fit import budget_save
from scipy.spatial import cKDTree
from sculpt_cast import CAST, checked

from . import binding, glasses, hands, topology, trousers

ROOT = Path(__file__).resolve().parents[4]
SOURCE = "51d5bf18c0a774340c78cbc018e63a4832a78304ee243d05fbb2d0f2d9de8213"
GUIDE = "e74b2fea70a345d335e39de988a348ae93721c4854f71c5b3f2c8620fea536c7"
SUIT = "R06_casualsuit"
PARTS = {
    "v": ("Skin", 7143),
    "eyes": ("high-poly", 276),
    "cap": ("Skin", 2452),
    "coat": (SUIT, 6256),
    "pants": (SUIT, 5341),
    "shoes": (SUIT, 759),
    "socks": (SUIT, 144),
    "laces": (SUIT, 52),
    "hands": ("Skin", 1709),
}


def extract_font(work):
    font = ROOT / "content/fonts/campus-sc.res"
    target = work / "reader.otf"
    subprocess.run(
        [
            "godot",
            "--headless",
            "--path",
            str(work),
            "--script",
            str(Path(__file__).with_name("font.gd")),
            "--",
            str(font),
            str(target),
        ],
        check=True,
    )
    return target.read_bytes()


def prepare(actor, guide, parts):
    raw = {k: p[1] for k, p in parts.items()}
    raw.update({k + "_t": p[2] for k, p in parts.items() if k != "v"})
    _, _, b, h, m = landmarks(actor, guide)
    _, v, t, r, j = parts["v"]
    ids = b[r][np.unique(j, return_index=True)[1]]
    raw.update(guide=h[ids], paired=m[ids])
    raw["t"], flip = glasses.fix(v, t)
    raw["ring"] = edge = next(topology.loops(raw["t"]))
    collar = next(i for i in topology.loops(raw["coat_t"]) if len(i) == len(edge))
    err, index = cKDTree(raw["coat"][collar]).query(v[edge])
    if len(edge) != 40 or err.max() > 0.001 or len(np.unique(index)) != 40:
        raise ValueError("R06 neck seam")
    raw["ct"] = collar[index]
    return raw, flip


def garments(d, pose):
    f = d["pants_t"]
    p = {"pants": trousers.tuck(trousers.inseam(trousers.crease(d["pants"], f), f))}
    p["shoes"] = trousers.welt(d["shoes"], d["shoes_t"])
    p["laces"] = trousers.bar(d["laces"], d["laces_t"], p["shoes"], d["shoes_t"])
    p["hands"] = hands.press(d["hands"], d["hands_t"], pose)
    return p


def export(actor, parts, raw, flip, mesh, pose, work):
    from . import reader, skin, wardrobe

    for name, (p, v, t, r, b) in parts.items():
        if name == "socks":
            continue
        q = mesh[name]
        if name == "v":
            idx = np.flatnonzero(r[p["indices"][:, 0]])[flip]
            p["indices"][idx] = p["indices"][idx, ::-1]
            t = raw["t"]
        p["POSITION"][r] = q[b] * 0.001
        if name in ("v", "cap"):
            binding.skull(p, r, b, q)
        if name in ("v", "coat"):
            binding.bind(p, r, b, q, t, raw["ct" if name == "coat" else "ring"], name == "coat")
        if name == "hands":
            hands.grip(p, r, b, q, t)
        if name == "coat":
            binding.shroud(p, q, t, r, b)
        mix = np.ones(len(q))
        if name in ("v", "cap"):
            mix = np.clip(np.linalg.norm(v - q, axis=1) * 0.56 + 0.16, 0.0, 0.94)
        surface(p, r, vertex_normals(q, t)[b], mix[b])
    hair = actor.by_name("R06_CombedHair")
    hair["POSITION"][:] = mesh["hair"] * 0.001
    hair["NORMAL"][:] = vertex_normals(mesh["hair"], hair["indices"])
    hair["TEXCOORD_0"][:, 0] = mesh["shade"]
    reader.typeset(actor, extract_font(work))
    reader.book(actor.by_name("R06_ReadingBook"), pose)
    glasses.dress(actor, mesh["v"], raw["t"])
    ao = mesh["cloth_ao"]
    start = sum(len(p[1]) for p in parts.values() if p[0]["material"] == SUIT)
    fingers = (parts["hands"], mesh["hands"], ao[start : start + len(mesh["hands"])])
    job = (mesh["v"], raw["t"], *parts["v"][3:], mesh["face_ao"])
    skin.dye(actor, job, fingers)
    wardrobe.fit(actor, mesh, parts, ao)


def fit(actor, guide, work):
    parts = {key: piece(actor, *spec) for key, spec in PARTS.items()}
    raw, flip = prepare(actor, checked(guide, GUIDE), parts)
    clip = next(c for c in actor.doc["animations"] if c["name"] == "read_loop")
    pose = Rig(actor.g).pose(clip, 0.0)
    mesh = garments(raw, pose)
    files = work / "teacher.npz"
    np.savez(files, **(raw | mesh))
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
            str(files),
        ],
        check=True,
    )
    with np.load(files.with_suffix(".finish.npz")) as data:
        mesh.update(data)
    export(actor, parts, raw, flip, mesh, pose, work)


def generate(source, work):
    actor = checked(source / CAST / "teacher.glb", SOURCE)
    guide = source / "guides/teacher.glb"
    fit(actor, guide, work)
    output = work / "teacher.glb"
    budget_save(actor, output)
    if output.stat().st_size > (source / CAST / output.name).stat().st_size:
        raise ValueError("R06 file size exceeds v0.8.3")
    return output
